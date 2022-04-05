#!/usr/bin/env python

# Python Imports
import numpy as np
import sys, os

# ROS Imports
import rospy
from core_feedback_msgs.msg import Objects, TactorsMskVal, Audio
from rtk_msgs.msg import RTKSignal
from dynamic_reconfigure.server import Server
from core_feedback_ros.cfg import UserFeedbackConfig
from sensor_msgs.msg import Image
from geometry_msgs.msg import Pose
from cv_bridge import CvBridge
from nav_msgs.msg import Path as NavPath
import tf
from tf.transformations import quaternion_matrix


# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/src'))
from UserFeedback import UserFeedback
from feedback import *
from processing.ImplantCrop import ImplantCrop
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../cfg/load'))
from implant_crop_cfg import implant_crop_cfg

################################################################################
# UserFeedbackNode
################################################################################
class UserFeedbackNode:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('user_feedback_node', anonymous=True)

        # ImplantCrop
        cfg = implant_crop_cfg()
        implant_crop = ImplantCrop(cfg)

        # User feedback
        # TODO: ADD DIST THRESH AS A ROS PARAMETER, ADD TO YAML FILE
        dist_thresh = 1.0
        self.user_feedback = UserFeedback(implant_crop, dist_thresh)

        # Subscribers
        rospy.Subscriber("/user_feedback_node/objects", Objects, self.objects_callback)
        rospy.Subscriber("/user_feedback_node/goal", Pose, self.goal_callback)
        rospy.Subscriber("/user_feedback_node/path", NavPath, self.path_callback)
        rospy.Subscriber("/user_feedback_node/image", Image, self.image_callback)

        # TF Listener
        self.listener = tf.TransformListener()

        # Publishers
        self.audio_publisher = rospy.Publisher("/user_feedback_node/audio", Audio)
        self.haptics_publisher = rospy.Publisher("/user_feedback_node/haptics", TactorsMskVal)
        self.visual_publisher = rospy.Publisher("/user_feedback_node/visual", Image)

        # Dynamic Parameters
        srv = Server(UserFeedbackConfig, self.param_callback)

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publish loop
        self.publish_loop()


    def param_callback(self, config, level):

        # Command
        if "audio" in config.path_strategies.split():
            self.user_feedback.options["path"]["audio"] = True
        else:
            self.user_feedback.options["path"]["audio"] = False
        if "haptics" in config.path_strategies.split():
            self.user_feedback.options["path"]["haptics"] = True
        else:
            self.user_feedback.options["path"]["haptics"] = False
        if "visual" in config.path_strategies.split():
            self.user_feedback.options["path"]["visual"] = True
        else:
            self.user_feedback.options["path"]["visual"] = False

        # Goal
        if "audio" in config.goal_strategies.split():
            self.user_feedback.options["goal"]["audio"] = True
        else:
            self.user_feedback.options["goal"]["audio"] = False
        if "haptics" in config.goal_strategies.split():
            self.user_feedback.options["goal"]["haptics"] = True
        else:
            self.user_feedback.options["goal"]["haptics"] = False
        if "visual" in config.goal_strategies.split():
            self.user_feedback.options["goal"]["visual"] = True
        else:
            self.user_feedback.options["goal"]["visual"] = False

        # Objects
        if "audio" in config.objects_strategies.split():
            self.user_feedback.options["objects"]["audio"] = True
        else:
            self.user_feedback.options["objects"]["audio"] = False
        if "haptics" in config.objects_strategies.split():
            self.user_feedback.options["objects"]["haptics"] = True
        else:
            self.user_feedback.options["objects"]["haptics"] = False
        if "visual" in config.objects_strategies.split():
            self.user_feedback.options["objects"]["visual"] = True
        else:
            self.user_feedback.options["objects"]["visual"] = False

        # Image
        if "audio" in config.image_strategies.split():
            self.user_feedback.options["image"]["audio"] = True
        else:
            self.user_feedback.options["image"]["audio"] = False
        if "haptics" in config.image_strategies.split():
            self.user_feedback.options["image"]["haptics"] = True
        else:
            self.user_feedback.options["image"]["haptics"] = False
        if "visual" in config.image_strategies.split():
            self.user_feedback.options["image"]["visual"] = True
        else:
            self.user_feedback.options["image"]["visual"] = False

        return config


    def objects_callback(self, msg):

        # Convert ros message to python
        objects = []
        for obj_msg in msg.objects:
            obj = {"objectType":obj_msg.objectType, 
                   "objectDist":obj_msg.objectDist, 
                   "objectPixel":[obj_msg.objectPixel.x, obj_msg.objectPixel.y],
                   "objectPosition":[obj_msg.objectPosition.x, 
                                     obj_msg.objectPosition.y,
                                     obj_msg.objectPosition.z]}
            objects.append(obj)

        # Call objects feedback
        self.user_feedback.process_objects(objects)

        # Publish visual feedback
        if (self.user_feedback.options["objects"]["visual"]):
            visual_output = self.user_feedback.feedback_visual()
            if visual_output is not None:
                visual_msg = self.cv_bridge.cv2_to_imgmsg(visual_output, encoding="passthrough")
                self.visual_publisher.publish(visual_msg)


    def goal_callback(self, msg):

        # Call goal feedback
        self.user_feedback.process_goal(msg.data)


    def path_callback(self, msg):

        # Get TF tranform from world to cameras
        try:
            (trans,rot) = self.listener.lookupTransform('/device_base/base_link', '/world', rospy.Time(0))
        except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
            return
        F = quaternion_matrix(rot)
        F[0:3, 3] = np.array(trans)

        # Convert ros message to python
        path = np.zeros((4, len(msg.poses)))
        path[3, :] = np.ones(len(msg.poses))
        for (i, pose_stamped) in enumerate(msg.poses):
            path[0, i] = pose_stamped.pose.position.x
            path[1, i] = pose_stamped.pose.position.y
        
        # Transform path to body frame
        path = np.dot(F, path)

        # Call path feedback
        self.user_feedback.process_path(path[0:2, :])


    def image_callback(self, msg):

        # Convert message to CV image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Call image feedback
        self.user_feedback.process_image(image)

        # Publish visual feedback
        if (self.user_feedback.options["image"]["visual"]):
            visual_output = self.user_feedback.feedback_visual()
            if visual_output is not None:
                visual_msg = self.cv_bridge.cv2_to_imgmsg(visual_output, encoding="passthrough")
                self.visual_publisher.publish(visual_msg)


    def publish_loop(self):

        # Loop at 100 Hz
        rate = rospy.Rate(100)
        while not rospy.is_shutdown():

            # Get feedback

            # Publish audio feedback
            audio_output = self.user_feedback.feedback_audio()
            

            audio_msg = Audio()
            if(len(audio_output) > 0):
                for audio in audio_output:
                    audio_msg.text = audio['text']
                    audio_msg.location.x = audio['location'][0]
                    audio_msg.location.y = audio['location'][1]
                    audio_msg.location.z = audio['location'][2]
                    self.audio_publisher.publish(audio_msg)

            # Publish haptics feedback
            haptics_output = self.user_feedback.feedback_haptics()
            haptics_msg = TactorsMskVal()
            haptics_msg.mask = haptics_output['mask']
            haptics_msg.value = haptics_output['value']
            self.haptics_publisher.publish(haptics_msg)

            # # Publish visual feedback
            # visual_output = self.user_feedback.feedback_visual()
            # if visual_output is not None:
            #     visual_msg = self.cv_bridge.cv2_to_imgmsg(visual_output, encoding="passthrough")
            #     self.visual_publisher.publish(visual_msg)

            # Pause for rate
            rate.sleep()


# Main function
if __name__ == '__main__':
    try:
        ufn = UserFeedbackNode()
    except rospy.ROSInterruptException:
        pass