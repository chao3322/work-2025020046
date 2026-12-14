#!/usr/bin/env python3
import sys
import rospy
from beginner_tutorials.srv import AddTwoInts


def add_two_ints_client(x, y):
    rospy.wait_for_service('add_two_ints')
    try:
        proxy = rospy.ServiceProxy('add_two_ints', AddTwoInts)
        resp = proxy(x, y)
        return resp.sum
    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: %s", e)


if __name__ == '__main__':
    if len(sys.argv) == 3:
        x, y = int(sys.argv[1]), int(sys.argv[2])
    else:
        print("Usage: add_two_ints_client.py X Y")
        sys.exit(1)
    print("%d + %d = %d" % (x, y, add_two_ints_client(x, y)))
