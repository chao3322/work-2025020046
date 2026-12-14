#!/usr/bin/env python3
import rospy
import tf2_ros
import geometry_msgs.msg
from tf.transformations import quaternion_from_euler
from turtlesim.msg import Pose


class PoseToTf:
    def __init__(self):
        self.br = tf2_ros.TransformBroadcaster()
        self.origin = None
        rospy.Subscriber('/turtle1/pose', Pose, self.callback)
        rospy.loginfo("pose_to_tf started")

    def callback(self, msg):
        if self.origin is None:
            self.origin = (msg.x, msg.y)

        t = geometry_msgs.msg.TransformStamped()
        t.header.stamp = rospy.Time.now()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = msg.x - self.origin[0]
        t.transform.translation.y = msg.y - self.origin[1]
        t.transform.translation.z = 0.0

        q = quaternion_from_euler(0, 0, msg.theta)
        t.transform.rotation.x = q[0]
        t.transform.rotation.y = q[1]
        t.transform.rotation.z = q[2]
        t.transform.rotation.w = q[3]

        self.br.sendTransform(t)


if __name__ == '__main__':
    rospy.init_node('pose_to_tf')
    PoseToTf()
    rospy.spin()
