cat > ~/catkin_ws/src/beginner_tutorials/scripts/odom_tf.py <<'EOF'
#!/usr/bin/env python3
import rospy
import tf2_ros
import geometry_msgs.msg
from nav_msgs.msg import Odometry

br = tf2_ros.TransformBroadcaster()


def cb(msg):
    t = geometry_msgs.msg.TransformStamped()
    t.header.stamp = rospy.Time.now()
    t.header.frame_id = 'odom'
    t.child_frame_id = 'base_footprint'
    t.transform.translation.x = msg.pose.pose.position.x
    t.transform.translation.y = msg.pose.pose.position.y
    t.transform.translation.z = msg.pose.pose.position.z
    t.transform.rotation = msg.pose.pose.orientation
    br.sendTransform(t)


if __name__ == '__main__':
    rospy.init_node('odom_tf')
    rospy.Subscriber('/odom', Odometry, cb)
    rospy.spin()
EOF
chmod +x ~/catkin_ws/src/beginner_tutorials/scripts/odom_tf.py