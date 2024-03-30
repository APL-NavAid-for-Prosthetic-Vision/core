

# sys
from enum import Enum
import sys, os

# ROS Imports
import rospy

from std_msgs.msg import Empty as EmptyMsg
from nav_msgs.msg import Path
from geometry_msgs.msg import PoseStamped
from std_srvs.srv import Trigger, TriggerRequest, TriggerResponse
from geometry_msgs.msg import PoseWithCovarianceStamped

from rviz_plugin_waypoint_selector.msg import Waypoints, Waypoint
from core.srv import NavGoals, NavGoalsRequest


esp = sys.float_info.epsilon

class NavState(Enum):
    IDLE = 0
    NAVIGATING = 1


class GoalNavStat:

    def __init__(self):
        
        rospy.init_node('goal_nav_stat_node', anonymous=False)


        ## Run time variables
        self.is_desired_path_available = False
        self.desired_path = Path()
        self.nav_path = Path()
        self.nav_path_current_index = 0

        self.state = NavState.IDLE

        self.final_goal_reached = False
        self.final_goal_reached_stamp = rospy.Time(0)
        

        # publish
        self.pub_target_nav_path = rospy.Publisher("/core/target_nav_path", Path, queue_size=1)
        self.pub_nav_path = rospy.Publisher("/core/nav_path", Path, queue_size=1)


        # subscriber
        rospy.Subscriber("/core/nav_starts", EmptyMsg, self.nav_starts_callback, queue_size=1)
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.pose_callback, queue_size=1)
        rospy.Subscriber("/core/nav_stops", EmptyMsg, self.nav_stop_callback, queue_size=1)
        rospy.Subscriber("/core/nav_final_goal_reached", EmptyMsg, self.nav_final_goal_callback, queue_size=1)
        

        # service
        self.desired_nav_goals_topic = "/core/get_desired_nav_goals"
        self.get_desired_nav_goals_service = rospy.Service(self.desired_nav_goals_topic, Trigger, self.get_desired_path_callback)


        # TODO timer async update 



    def get_desired_path_callback(self, req: TriggerRequest):
        """ service callback to get desired path from core
        it publish it for rviz
        """

        res = TriggerResponse()

        get_nav_goals = "/core/get_nav_goals"
        proxy_get_nav_goals  = rospy.ServiceProxy(get_nav_goals, NavGoals)


        # wait for service to come online 
        timeout_period = 10.0
        try:
            rospy.wait_for_service(get_nav_goals, timeout_period)
        except rospy.ROSException as e:
            rospy.logerr(f"Timeout waiting for service '{get_nav_goals}'")
            res.success = False
            return res


        # send service request
        reqMsg = NavGoalsRequest()
        reqMsg.save_to_file = False
        try:
            proxy_response = proxy_get_nav_goals(reqMsg)
            rospy.logwarn(f"proxy_response  proxy_get_nav_goals :")
        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: %s"%e)
            res.success = False
            return res

        
        # reset path
        self.desired_path = Path()

        # update desired path (ground truth path)
        for waypts in proxy_response.waypoints:

            pose = PoseStamped()
            pose.header.seq = int(waypts.name.split('_')[-1])
            pose.header.stamp = rospy.Time.now()
            pose.header.frame_id = "map"
            pose.pose.position.x = waypts.position.x
            pose.pose.position.y = waypts.position.y
            pose.pose.position.z = waypts.position.z

            # TODO calculate direction towards the next point

            # add to poses
            self.desired_path.poses.append(pose)

        
        # publish path for Rviz
        self.desired_path.header.frame_id = "map"
        self.desired_path.header.stamp = rospy.Time.now()
        self.pub_target_nav_path.publish(self.desired_path)

        self.is_desired_path_available = True
        res.success = True

        return res


    def nav_starts_callback(self, msg: EmptyMsg):
        """ callback to acknowledge navigation has started 
        """

        # reset path
        self.nav_path = Path()
        self.final_goal_reached = False
        self.final_goal_reached_stamp = rospy.Time(0)

        self.state = NavState.NAVIGATING


    def nav_stop_callback(self, msg: EmptyMsg):
        """ callback to acknowledge navigation has stopped
        """

        self.state = NavState.IDLE


    def pose_callback(self, msg: PoseWithCovarianceStamped):
        """ callback to newest pose
        newest pose is only updated while navigating
        """


        if self.state == NavState.IDLE:
            return
        
        # update path
        pose = PoseStamped()
        pose.header.stamp = msg.header.stamp
        pose.pose.position = msg.pose.pose.position
        pose.pose.orientation = msg.pose.pose.orientation

        self.nav_path.poses.append(pose)
        self.nav_path_current_index += 1

        if self.final_goal_reached:
            
            self.final_goal_pose = PoseStamped()

            # find the corresponding pose based on recorded time
            # starting from the most recent
            previous_pose_stamp = 0
            for nav_pose in reversed(self.nav_path.poses):
                
                stamp_diff  = abs(nav_pose.header.stamp.secs - self.final_goal_reached_stamp.secs)
                # if stamp_diff == 0 or stamp_diff <= esp:
                #     # this most be the pose
                # elif 

                # previous_pose_stamp = nav_pose.header.stamp



    def nav_final_goal_callback(self, msg: EmptyMsg):
        """ callback when the final goal has been reached.

        """

        self.final_goal_reached_stamp = rospy.Time.now()
        self.final_goal_reached = True

#
# Main 
#
if __name__ == '__main__':
   
    goalNavStat = GoalNavStat()
            
    rospy.spin()

  
    