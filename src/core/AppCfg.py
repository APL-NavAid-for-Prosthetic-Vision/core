import rospy
from sensor_msgs.msg import CameraInfo

class AppCfg:

    def __init__(self):

        # camera info
        self.get_camera_info_from_device = rospy.get_param('camera_cfg/get_camera_info_from_device', False)
        self.get_camera_info_from_device_topic = rospy.get_param('camera_cfg/get_camera_info_from_device_topic', '/d400/color/camera_info')
        
        self.caminfo_received_from_device = False
        self.caminfo = None

        if self.get_camera_info_from_device:
            # get camera info from device topic
            while not self.caminfo_received_from_device:
                try:
                    self.caminfo = rospy.wait_for_message(self.get_camera_info_from_device_topic, CameraInfo, timeout=5)
                except rospy.ROSException:
                    rospy.logwarn(f"waiting for camera info from topic {self.get_camera_info_from_device_topic}; no message recieved for 5 seconds")
                else:
                    self.caminfo_received_from_device = True
        else:
            # get camera info from ROS parameters
            self.caminfo = CameraInfo()
            self.caminfo.D = rospy.get_param('camera_cfg/D', [-0.0556810162961483, 0.06488396972417831, -0.00011719269241439179, 0.0005798974307253957, -0.02030332386493683])
            self.caminfo.K = rospy.get_param('camera_cfg/K', [417.6982421875, 0.0, 423.0746154785156, 0.0, 417.4208984375, 250.03692626953125, 0.0, 0.0, 1.0])
            self.caminfo.P = rospy.get_param('camera_cfg/P', [417.6982421875, 0.0, 423.0746154785156, 0.0, 0.0, 417.4208984375, 250.03692626953125, 0.0, 0.0, 0.0, 1.0, 0.0])
            self.caminfo.R = rospy.get_param('camera_cfg/R', [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0])
            self.caminfo.binning_x = rospy.get_param('camera_cfg/binning_x', 0)
            self.caminfo.binning_y = rospy.get_param('camera_cfg/binning_y', 0)
            self.caminfo.distortion_model = rospy.get_param('camera_cfg/distortion_model', "plumb_bob")
            self.caminfo.height = rospy.get_param('camera_cfg/height', 480)
            self.caminfo.width = rospy.get_param('camera_cfg/width', 848)
            self.caminfo.roi.do_rectify = rospy.get_param('camera_cfg/roi/do_rectify', False)
            self.caminfo.roi.height = rospy.get_param('camera_cfg/roi/height', 0)
            self.caminfo.roi.width = rospy.get_param('camera_cfg/roi/width', 0)
            self.caminfo.roi.x_offset = rospy.get_param('camera_cfg/roi/x_offset', 0)
            self.caminfo.roi.y_offset = rospy.get_param('camera_cfg/roi/y_offset', 0)            


    def get_app_cfg(self):

        cfg = {'haptic':{}}
        # haptic cfg
        tactor_functional_indexes = {}
        tactor_index_functions = rospy.get_param('haptic/tactor_index_functions', ['far_left','left','right','far_right','reserved','up','reserved','down'])
        for i,function in enumerate(tactor_index_functions):
            if function != 'reserved':
                tactor_functional_indexes[function] = i
        cfg['haptic']['tactor_index_functions'] = tactor_index_functions 
        cfg['haptic']['tactor_functional_indexes'] = tactor_functional_indexes
        return cfg


    def get_cam_cfg(self):
        """
        Return camera configuration as a sensor_msgs.CameraInfo type
        """
        return self.caminfo


    def get_user_cfg(self):
        """
        Return user configuration as a dictionary
        """
        cfg = {'implant':{}, 'haptic':{}, 'argus_filters':{}}
        # implant
        cfg['implant']['width'] = rospy.get_param('user_cfg/implant/width', 10)    
        cfg['implant']['height'] = rospy.get_param('user_cfg/implant/height', 6)
        cfg['implant']['fov_w'] = rospy.get_param('user_cfg/implant/fov_w', 17.9)
        cfg['implant']['fov_h'] = rospy.get_param('user_cfg/implant/fov_h', 10.8)    
        cfg['implant']['argus_rotation'] = rospy.get_param('user_cfg/implant/argus_rotation', 0)
        cfg['implant']['argus_offset_x'] = rospy.get_param('user_cfg/implant/argus_offset_x', 0)
        cfg['implant']['argus_offset_y'] = rospy.get_param('user_cfg/implant/argus_offset_y', 0)
        # haptic 
        cfg['haptic']['invert_y'] = rospy.get_param('user_cfg/haptic/invert_y', False)    
        # argus filters
        cfg['argus_filters'] = {'DoG':{}, 'contrast_enhancement':{}}
        cfg['argus_filters']['DoG']['weight_center'] = rospy.get_param('user_cfg/argus_filters/DoG/weight_center', 8)
        cfg['argus_filters']['DoG']['weight_surround'] = rospy.get_param('user_cfg/argus_filters/DoG/weight_surround', -4)
        cfg['argus_filters']['contrast_enhancement']['contrast_gain'] = rospy.get_param('user_cfg/argus_filters/contrast_enhancement/contrast_gain', 2)
        cfg['argus_filters']['contrast_enhancement']['invariant_pixel_count'] = rospy.get_param('user_cfg/argus_filters/contrast_enhancement/invariant_pixel_count', 100)
        return cfg
