#!/usr/bin/env python3
from beginner_tutorials.srv import AddTwoInts, AddTwoIntsResponse
import rospy


def handle_add_two_ints(req):
    result = req.a + req.b
    rospy.loginfo("%d + %d = %d", req.a, req.b, result)
    return AddTwoIntsResponse(result)


if __name__ == '__main__':
    rospy.init_node('add_two_ints_server')
    rospy.Service('add_two_ints', AddTwoInts, handle_add_two_ints)
    rospy.loginfo("Ready to add two ints.")
    rospy.spin()
