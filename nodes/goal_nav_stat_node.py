

# sys
from enum import Enum
import sys, os
import math
from threading import Thread, Lock
import pathlib
import datetime
import yaml
import copy

# ROS Imports
import rospy

from std_msgs.msg import Empty as EmptyMsg
from nav_msgs.msg import Path
from geometry_msgs.msg import PoseStamped, Pose
from std_srvs.srv import Trigger, TriggerRequest, TriggerResponse
from geometry_msgs.msg import PoseWithCovarianceStamped, Point as PointMsg
from visualization_msgs.msg import Marker

from rviz_plugin_waypoint_selector.msg import Waypoints, Waypoint
from core.srv import NavGoals, NavGoalsRequest


esp = sys.float_info.epsilon


##
# Public supporting methods
#
##

def calEuclideanDist(goal_position: PointMsg, desired_goal_position: PointMsg) -> float:
    """ 
    Supporting function to calculate the Euclidean distance of two points
    
    Parameters:
    - goal_position (geometry_msgs/Point):
    - desired_goal_position (geometry_msgs/Point):

    Returns:
    - float: The euclidean distance of between two points
    """

    sqrtDist = (desired_goal_position.x - goal_position.x) ** 2 + (desired_goal_position.y - goal_position.y) ** 2 + (desired_goal_position.z - goal_position.z) ** 2
    dist = math.sqrt(sqrtDist)

    return dist

##
# Public Supporting Classes
#
##

class NavState(Enum):
    IDLE = 0
    NAVIGATING = 1



##
# Public Classes
#
##

class GoalNavStat:

    def __init__(self):
        
        rospy.init_node('goal_nav_stat_node', anonymous=False)


        ## Run time variables
        self.starting_pose = Pose()
        self.current_pose = Pose()
        self.current_pose_lock = Lock()

        self.is_desired_path_available = False
        self.desired_path = Path()
        self.desired_final_goal_pose = PoseStamped() 
        self.metric_data_desired_path = {}

        self.nav_path = Path()
        self.nav_path_current_index = -1
        self.nav_path_lock = Lock()

        self.state = NavState.IDLE

        self.final_goal_reached = False
        self.final_goal_reached_index = 0

        self.final_goal_pose = PoseStamped()
        self.final_goal_index = 0
        self.analyzed = False
        self.final_to_desired_goal_dist = 0

        self.processing_thread = None
        self.processing_thread_completed = False
        self.processing_thread_completed_lock = Lock()
        self.trials_metric_data_path = {"nav_data": []}

        self.user_home_dir = pathlib.Path.home()

        # publisher
        self.pub_target_nav_path = rospy.Publisher("/core/stats/target_nav_path", Path, queue_size=2)
        self.pub_nav_path = rospy.Publisher("/core/stats/nav_path", Path, queue_size=2)
        self.pub_final_goal_marker = rospy.Publisher("/core/stats/final_goal_marker", Marker, queue_size=2)

        # subscriber
        rospy.Subscriber("/core/nav_starts", EmptyMsg, self.nav_starts_callback, queue_size=1)
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.pose_callback, queue_size=1)
        rospy.Subscriber("/core/nav_stops", EmptyMsg, self.nav_stop_callback, queue_size=1)
        rospy.Subscriber("/core/nav_final_goal_reached", EmptyMsg, self.nav_final_goal_callback, queue_size=1)
        
        # service
        self.get_desired_nav_goals_service = rospy.Service("/core/stats/get_desired_nav_goals", Trigger, self.get_desired_path_callback)
        self.save_metrics_data_service = rospy.Service("/core/stats/save_metrics_data", Trigger, self.save_metrics_data_callback)
        self.clear_trial_path_service = rospy.Service("/core/stats/clear_trial_path_data", Trigger, self.clear_trial_path_callback)

        # Timer event
        self.async_update_timer = rospy.Timer(rospy.Duration(0.5), self.async_timer_update_callback)


    def async_timer_update_callback(self, event):
        """ 
        
        """

        if self.is_desired_path_available:
            # update the ground truth path
            # 
            # publish path for Rviz
            self.desired_path.header.stamp = rospy.Time.now()
            self.pub_target_nav_path.publish(self.desired_path)

        if self.final_goal_reached and self.analyzed:
            if self.processing_thread is not None:
                with self.processing_thread_completed_lock:
                    if self.processing_thread_completed:
                        self.processing_thread = None
                        self.processing_thread_completed = False

        if self.state == NavState.NAVIGATING or self.final_goal_reached:

            # update the navigation path

            if self.processing_thread is not None:
                with self.nav_path_lock:
                    self.nav_path.header.frame_id = "map"
                    #self.nav_path.header.seq = 
                    self.nav_path.header.stamp = rospy.Time.now()
                    nav_path = copy.deepcopy(self.nav_path)
            else:
                self.nav_path.header.frame_id = "map"
                #self.nav_path.header.seq = 
                self.nav_path.header.stamp = rospy.Time.now()
                nav_path = self.nav_path   # soft copy

            self.pub_nav_path.publish(nav_path)

            # final goal reached
            if self.final_goal_reached and not self.analyzed:

                rospy.loginfo(f"  final_goal_reached: analysing data ... ")
                
                # find the final goal pose, based  the final goal reached signal,
                #  We need to cosider that the recorde final goal reached signal might reflect and delayed response
                #  
                final_goal_pose = PoseStamped()

                # most probable pose instance
                final_goal_pose = nav_path.poses[self.final_goal_reached_index]
                final_goal_index = self.final_goal_reached_index

                final_goal_position = final_goal_pose.pose.position
                desired_final_goal_position = self.desired_final_goal_pose.pose.position

                # using Euclidean distance calculate the cartesian distance between points
                final_to_desired_dist = calEuclideanDist(final_goal_position, desired_final_goal_position)
                updated_cnt = 0
                max_cnt_search = 4 # num of point 

                # check if any other near point in the path is closer ( instance earlier that index recorded with self.final_goal_reached_index )
                for nav_pose in reversed(nav_path.poses):

                    # ingnore poses capture after final goal reached
                    if nav_pose.header.seq >= self.final_goal_reached_index:
                        continue
                    
                    # position distance test
                    temp_position = nav_pose.pose.position
                    dist = calEuclideanDist(temp_position, desired_final_goal_position)

                    if dist < final_to_desired_dist:
                        final_to_desired_dist = dist
                        final_goal_index = nav_pose.header.seq
                        final_goal_pose = nav_pose

                        # reset count of best fitting points
                        updated_cnt = 0

                    if updated_cnt >= max_cnt_search:
                        # Best fit was found, exit loop 
                        break

                    # update count 
                    updated_cnt += 1
                
                # update global var
                self.final_goal_index = final_goal_index
                self.final_goal_pose = final_goal_pose
                self.final_to_desired_goal_dist = final_to_desired_dist
                self.analyzed = True
                
                self.processing_thread = Thread(target=self.nav_data_calc_metrics, args=("calc_metric-thread",))
                self.processing_thread.start()

                # publish visual representation of final goal reached
                # It should only be send once.
                # marker msg
                marker = Marker()
                marker.id = 1    
                marker.header.frame_id = "map"
                marker.type = marker.SPHERE
                marker.action = marker.ADD
                marker.scale.x = 0.15  # size of the sphere
                marker.scale.y = 0.15
                marker.scale.z = 0.15
                marker.color.a = 0.8
                marker.color.r = 1.0
                marker.color.g = 0.0
                marker.color.b = 0.0
                marker.pose.orientation.w = 1.0
                marker.pose.position.x = self.final_goal_pose.pose.position.x
                marker.pose.position.y = self.final_goal_pose.pose.position.y
                marker.pose.position.z = self.final_goal_pose.pose.position.z

                self.pub_final_goal_marker.publish(marker)

        

    
    def get_desired_path_callback(self, req: TriggerRequest):
        """
        service callback to get desired path from core
        it publishs it for rviz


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
        reqMsg.save_to_file = True
        try:
            proxy_response = proxy_get_nav_goals(reqMsg)
            #rospy.logwarn(f"proxy_response  proxy_get_nav_goals returned ...")
        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: %s"%e)
            res.success = False
            return res

        
        # reset base path
        self.starting_pose = Pose()
        self.is_desired_path_available = False
        self.desired_path = Path()
        self.desired_final_goal_pose = PoseStamped() 
        self.metric_data_desired_path = {}

        msg = TriggerRequest()
        self.clear_trial_path_callback(msg)


        # include the current pose as the starting pose of the path
        with self.current_pose_lock:
            self.starting_pose = self.current_pose
        
        initial_pose = PoseStamped()
        initial_pose.header.seq = 0
        initial_pose.header.stamp = rospy.Time.now()
        initial_pose.header.frame_id = "map"
        initial_pose.pose = self.starting_pose
        self.desired_path.poses.append(initial_pose)

        # update desired path (ground truth path)
        for waypts in proxy_response.waypoints:

            pose = PoseStamped()
            pose.header.seq = int(waypts.name.split('_')[-1])  # should start at num 1 
            pose.header.stamp = rospy.Time.now()
            pose.header.frame_id = "map"
            pose.pose.position.x = waypts.position.x
            pose.pose.position.y = waypts.position.y
            pose.pose.position.z = waypts.position.z

            # TODO calculate direction towards the next point

            # add to poses
            self.desired_path.poses.append(pose)

        # last added waypoint will be designated as target goal
        self.desired_final_goal_pose = self.desired_path.poses[-1]

        # calc the metric data from the target path (ground truth)
        metric_data_desired_path = self.__calc_metric_data(self.desired_path, target_data=True)
        
        self.metric_data_desired_path["target_data"] = metric_data_desired_path
        # TODO set from external parameter
        self.metric_data_desired_path["target_data"]["description"] = "b201-simple loop" 

        # publish path for Rviz
        self.desired_path.header.frame_id = "map"
        self.desired_path.header.stamp = rospy.Time.now()
        self.pub_target_nav_path.publish(self.desired_path)

         # update the navigation path
        self.nav_path.header.frame_id = "map"
        self.nav_path.header.stamp = rospy.Time.now()
        #self.nav_path.header.seq = 
        self.pub_nav_path.publish(self.nav_path)

        self.is_desired_path_available = True
        res.success = True

        return res


    def save_metrics_data_callback(self, req: TriggerRequest):
        """ 
        
        """

        resp = TriggerResponse()

        # wait until processing of last trial has completed
        if self.final_goal_reached:
            if self.processing_thread is not None:
                self.processing_thread.join()
                self.processing_thread = None

        ## TODO updat path as external, for now relative to user 
        store_dir = "workspace/rosbags/nav_goals"
        file_name = "nav_goal_data_metrics"
        output_file_dir = os.path.join(self.user_home_dir, store_dir)

        # create folder if needed
        if not os.path.isdir(output_file_dir):
            os.makedirs(output_file_dir)

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_filename = f"{file_name}_{timestamp}.txt"

        output_filename_path = os.path.join(output_file_dir, output_filename)

        metrics_data = {}
        metrics_data = self.metric_data_desired_path

        metrics_data.update(self.trials_metric_data_path)

        with open(output_filename_path, 'w') as file:
            yaml.dump(metrics_data, file, default_flow_style=False)


        resp.success = True


        return resp
    
    def clear_trial_path_callback(self, req: TriggerRequest):
        """
        
        """
        resp = TriggerResponse()

        if self.state == NavState.NAVIGATING:
            # final goal reached not reached
            if not self.final_goal_reached:
                metric_data = {}
                metric_data["description"] = "void"
                metric_data["goal_reached"] = False
    
                self.trials_metric_data_path["nav_data"].append(metric_data)


        self.nav_path = Path()
        self.nav_path_current_index = -1

        self.final_goal_reached = False
        self.final_goal_reached_index = 0

        self.final_goal_pose = PoseStamped()
        self.final_goal_index = 0
        self.analyzed = False
        self.final_to_desired_goal_dist = 0

        resp.success = True

        return resp


    def nav_starts_callback(self, msg: EmptyMsg):
        """ callback to acknowledge navigation has started 
        """

        if not self.is_desired_path_available:
            rospy.loginfo(f"desired path data would be calc automatically")
            msg = TriggerRequest()
            self.get_desired_path_callback(msg)

        # reset global run time variable for new test run
        # ground truth data is not modified
        msg = TriggerRequest()
        self.clear_trial_path_callback(msg)


        # update state
        self.state = NavState.NAVIGATING


    def nav_stop_callback(self, msg: EmptyMsg):
        """ callback to acknowledge navigation has stopped
        """

        self.state = NavState.IDLE


    def pose_callback(self, msg: PoseWithCovarianceStamped):
        """ callback to newest pose
        newest pose is only updated while navigating
        """

        # update current pose
        with self.current_pose_lock:
            self.current_pose = msg.pose.pose


        if self.state == NavState.IDLE:
            return
        
        # update path
        self.nav_path_current_index += 1

        pose = PoseStamped()
        pose.header.stamp = msg.header.stamp
        pose.header.seq = self.nav_path_current_index 
        pose.pose.position = msg.pose.pose.position
        pose.pose.orientation = msg.pose.pose.orientation

        self.nav_path.poses.append(pose)
        
        

    def nav_final_goal_callback(self, msg: EmptyMsg):
        """ callback when the final goal has been reached.
        
        """

        rospy.loginfo(f" Final Goal Reached ... ")
        self.final_goal_reached_index = self.nav_path_current_index
        self.final_goal_reached = True


    def nav_data_calc_metrics(self, thread_name):
        """
        
        """

        rospy.loginfo(f" thread name - {thread_name}")
       
        ## hard coded for now ...
        ## TODO pass from external
        description = ""
        cnt_reached = 0
        for trial,data in enumerate(self.trials_metric_data_path["nav_data"]):
            if data["goal_reached"] == True:
                cnt_reached += 1

        if cnt_reached == 0:
            description = "visual feedback : 40x24 , fov:w=35.9, h=21.8"
        elif cnt_reached == 1:
            description = "visual feedback : 40x24 , fov:w=35.9, h=21.8; haptics"
        elif cnt_reached == 2:
            description = "visual feedback : 40x24 , fov:w=35.9, h=21.8; haptics; audio"
        else:
            description = "visual feedback : 40x24 , fov:w=35.9, h=21.8; haptics; audio, other"

        with self.nav_path_lock:
            nav_path = copy.deepcopy(self.nav_path)

        metric_data = self.__calc_metric_data(nav_path, target_data=False)

        metric_data["description"] = description

        #self.final_goal_pose.pose.position
        #self.final_goal_pose.pose.orientation
        metric_data["final_goal_pose"] = {}
        metric_data["final_goal_pose"]["position"] = {}
        metric_data["final_goal_pose"]["position"]["x"] = self.final_goal_pose.pose.position.x
        metric_data["final_goal_pose"]["position"]["y"] = self.final_goal_pose.pose.position.y
        metric_data["final_goal_pose"]["position"]["z"] = self.final_goal_pose.pose.position.z

        metric_data["final_to_desired_goal_dist"] = self.final_to_desired_goal_dist
        metric_data["goal_reached"] = True
        #
        diff = abs(metric_data["total_path_dist"] - self.metric_data_desired_path["target_data"]["total_path_dist"])
        metric_data["total_path_traveled_over_desired"] = diff

        self.trials_metric_data_path["nav_data"].append(metric_data)

        with self.processing_thread_completed_lock:
            self.processing_thread_completed = True


    def __calc_metric_data(self, pathMsg:Path, target_data=False) -> dict:
        """ 
        
        """

        metrics = {}

        path_poses = pathMsg.poses

        
        if target_data:
            ##
            # 1) dists_waypoint_sequence:   distances dic of waypoint sequence such { 1 = 0->1 : dist, 2 = 1->2 = dist, ... }
            # 2) total_path_dist: total distance of path; add distances of sequence of points (linear positions)
            #
            ##

            dists_waypoint_sequence = {}
            total_path_dist = 0

            for index, pose in enumerate(path_poses):
                if index == 0:
                    continue

                prev_index = index - 1
                position = path_poses[prev_index].pose.position
                desired_position = pose.pose.position

                # pose.header.seq : holds the waypoint's id
                waypoint_id = str(pose.header.seq)

                # 1)
                dist = calEuclideanDist(position, desired_position)
                dists_waypoint_sequence[waypoint_id] = dist
                # 2)
                total_path_dist += dist
                # 3)

            metrics["dists_waypoint_sequence"] = dists_waypoint_sequence
            metrics["total_path_dist"] = total_path_dist

            ##
            #
            ##

        else:
            #
            # navigation data
            #
            ##
            # 1) total_path_dist: total distance of path; add distances of sequence of points (linear positions)
            #
            ##

            total_path_dist = 0

            for index, pose in enumerate(path_poses):
                if index == 0:
                    continue

                prev_index = index - 1

                if prev_index >= self.final_goal_index:
                    break

                position = path_poses[prev_index].pose.position
                desired_position = pose.pose.position

                dist = calEuclideanDist(position, desired_position)
                total_path_dist += dist

            metrics["total_path_dist"] = total_path_dist


        return metrics

#
# Main 
#
if __name__ == '__main__':
   
    goalNavStat = GoalNavStat()
    
    # single thread update to the ROS callbacks
    rospy.spin()

  
    