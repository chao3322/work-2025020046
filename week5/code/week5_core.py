#!/usr/bin/env python3
"""Week 5 core: goal association, position check and continuous-stop confirmation.

All times are integer nanoseconds (ROS message time, not wall clock).
The tracker consumes three kinds of input in chronological order:

* dispatch(run_id, goal_id, point, map_id, t_ns, source)
* success(run_id, goal_id, map_id, status, t_ns, source)
* step(t_ns, err_m, v_lin, w_abs, pose_age_s)  -> one log record

Only the current dispatch is armed.  A confirmation is emitted at most once
per dispatch; switching the goal clears the success flag, the timing origin
and the trigger lock.
"""

import math

DEFAULT_THRESHOLDS = {
    "pos_tol": 0.35,          # m, planar distance to the goal
    "v_lin_max": 0.03,        # m/s, hypot(vx, vy)
    "w_max": 0.02,            # rad/s, abs(wz)
    "confirm_s": 2.0,         # s, continuous stop duration
    "max_gap_s": 0.20,        # s, largest allowed gap between speed samples
    "pose_max_age_s": 0.5,    # s, largest allowed age of the localization TF
}


def quat_to_yaw_deg(x, y, z, w):
    return math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def quat_rotate(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    ix = w * vx + y * vz - z * vy
    iy = w * vy + z * vx - x * vz
    iz = w * vz + x * vy - y * vx
    iw = -x * vx - y * vy - z * vz
    return (
        ix * w + iw * -x + iy * -z - iz * -y,
        iy * w + iw * -y + iz * -x - ix * -z,
        iz * w + iw * -z + ix * -y - iy * -x,
    )


class ArrivalTracker:
    """State machine for a single active goal."""

    def __init__(self, **thresholds):
        self.cfg = dict(DEFAULT_THRESHOLDS)
        self.cfg.update(thresholds)
        self._reset()

    def _reset(self):
        self.run_id = None
        self.goal_id = None
        self.point = None
        self.map_id = None
        self.dispatch_ns = None
        self.success = False
        self.success_ns = None
        self.success_source = None
        self.timing_start_ns = None
        self.confirmed = False
        self.confirm_ns = None
        self.confirm_source = None
        self.last_t_ns = None

    # ------------------------------------------------------------------ events
    def dispatch(self, run_id, goal_id, point, map_id, t_ns, source="dispatch"):
        """Start a new dispatch.  Clears success, timing origin and lock."""
        self._reset()
        self.run_id = run_id
        self.goal_id = goal_id
        self.point = point
        self.map_id = map_id
        self.dispatch_ns = int(t_ns)
        return {
            "kind": "dispatch", "run_id": run_id, "goal_id": goal_id,
            "point": point, "map_id": map_id, "t_ns": int(t_ns), "source": source,
        }

    def on_success(self, run_id, goal_id, map_id, status, t_ns, source="synthetic"):
        """Navigation result event.  Only status == 3 counts as success."""
        t_ns = int(t_ns)
        if self.goal_id is None:
            return {"kind": "success", "t_ns": t_ns, "accepted": False,
                    "reason": "no_active_goal", "source": source}
        if run_id != self.run_id or goal_id != self.goal_id or map_id != self.map_id:
            return {"kind": "success", "t_ns": t_ns, "accepted": False,
                    "reason": "old_run_or_other_goal", "source": source}
        if self.confirmed:
            return {"kind": "success", "t_ns": t_ns, "accepted": False,
                    "reason": "already_confirmed", "source": source}
        if int(status) != 3:
            return {"kind": "success", "t_ns": t_ns, "accepted": False,
                    "reason": "status_not_success", "status": int(status), "source": source}
        self.success = True
        self.success_ns = t_ns
        self.success_source = source
        self.timing_start_ns = None
        return {"kind": "success", "t_ns": t_ns, "accepted": True,
                "reason": "status_3", "status": 3, "source": source}

    # ------------------------------------------------------------------ samples
    def _base_record(self, t_ns):
        return {
            "run_id": self.run_id, "goal_id": self.goal_id, "point": self.point,
            "map_id": self.map_id, "stamp_ns": int(t_ns),
            "dispatch_ns": self.dispatch_ns,
            "success_ns": self.success_ns, "event_source": self.success_source,
            "px_map": None, "py_map": None, "err_m": None,
            "v_lin": None, "w_abs": None, "pose_age_s": None,
            "timing_start_ns": self.timing_start_ns,
            "elapsed_s": 0.0,
            "state": "WAIT_SUCCESS", "reason": "", "confirmed": False,
            "confirm_ns": None,
        }

    def step(self, t_ns, err_m=None, v_lin=None, w_abs=None, pose_age_s=None,
             px_map=None, py_map=None):
        """Consume one speed/localization sample at message time t_ns."""
        t_ns = int(t_ns)
        rec = self._base_record(t_ns)
        rec["px_map"], rec["py_map"] = px_map, py_map
        rec["err_m"], rec["v_lin"], rec["w_abs"], rec["pose_age_s"] = err_m, v_lin, w_abs, pose_age_s

        if self.goal_id is None:
            rec["state"], rec["reason"] = "IGNORED", "no_active_goal"
            return rec
        if not self.success:
            rec["reason"] = "success_missing"
            return rec
        if self.confirmed:
            rec["state"], rec["reason"], rec["confirmed"] = "CONFIRMED", "already_confirmed", True
            rec["confirm_ns"] = self.confirm_ns
            return rec
        if t_ns < self.success_ns:
            rec["reason"] = "before_success"
            return rec

        # --- time-order / sampling-gap checks -----------------------------
        reset_reason = None
        if self.last_t_ns is not None:
            if t_ns <= self.last_t_ns:
                reset_reason = "duplicate_or_reverse_time"
            elif (t_ns - self.last_t_ns) / 1e9 > self.cfg["max_gap_s"]:
                reset_reason = "gap_too_large"

        # --- data quality checks ------------------------------------------
        if reset_reason is None:
            if err_m is None or pose_age_s is None:
                reset_reason = "pose_missing"
            elif pose_age_s < 0:
                reset_reason = "pose_future"
            elif pose_age_s > self.cfg["pose_max_age_s"]:
                reset_reason = "pose_stale"
            elif err_m > self.cfg["pos_tol"]:
                reset_reason = "out_of_tolerance"
            elif not (math.isfinite(v_lin) and math.isfinite(w_abs)):
                reset_reason = "invalid_speed"
            elif v_lin > self.cfg["v_lin_max"] or w_abs > self.cfg["w_max"]:
                reset_reason = "moving"

        if reset_reason is not None:
            self.timing_start_ns = None
            rec["state"], rec["reason"] = "WAIT_STOP", reset_reason
            if self.last_t_ns is None or t_ns > self.last_t_ns:
                self.last_t_ns = t_ns
            return rec

        # --- continuous stop timing ---------------------------------------
        if self.timing_start_ns is None:
            self.timing_start_ns = t_ns
        elapsed = (t_ns - self.timing_start_ns) / 1e9
        rec["timing_start_ns"] = self.timing_start_ns
        rec["elapsed_s"] = round(elapsed, 6)
        self.last_t_ns = t_ns

        if elapsed >= self.cfg["confirm_s"]:
            self.confirmed = True
            self.confirm_ns = t_ns
            rec["state"], rec["reason"], rec["confirmed"] = "CONFIRMED", "confirmed", True
            rec["confirm_ns"] = self.confirm_ns
        else:
            rec["state"], rec["reason"] = "STOPPING", "stopped"
        return rec

    def summary(self):
        return {
            "run_id": self.run_id, "goal_id": self.goal_id, "point": self.point,
            "map_id": self.map_id, "dispatch_ns": self.dispatch_ns,
            "success_ns": self.success_ns, "success_source": self.success_source,
            "timing_start_ns": self.timing_start_ns,
            "confirmed": self.confirmed, "confirm_ns": self.confirm_ns,
        }

    def confirmation(self):
        """The single record handed to the Week 6 image picker (or None)."""
        if not self.confirmed:
            return None
        return {
            "run_id": self.run_id, "goal_id": self.goal_id,
            "map_id": self.map_id, "confirm_ns": self.confirm_ns,
            "event_source": self.success_source,
        }


