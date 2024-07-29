import rospy
from sensor_msgs.msg import CameraInfo

class AppCfg:

    def __init__(self):

        # camera
        #
        #  NOTE: we don't need separate parameters for the RGB and depth cameras
        #        because the depth images have been pre-aligned to the RGB images
        #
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
            self.caminfo.D = rospy.get_param('camera_cfg/D', [-0.05584029480814934, 0.06994368135929108, 0.00037272030021995306, 0.0007582629914395511, -0.022625187411904335])
            self.caminfo.K = rospy.get_param('camera_cfg/K', [382.69818115234375, 0.0, 325.4866027832031, 0.0, 382.1120910644531, 242.5453338623047, 0.0, 0.0, 1.0])
            self.caminfo.R = rospy.get_param('camera_cfg/R', [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0])
            self.caminfo.P = rospy.get_param('camera_cfg/P', [382.69818115234375, 0.0, 325.4866027832031, 0.0, 0.0, 382.1120910644531, 242.5453338623047, 0.0, 0.0, 0.0, 1.0, 0.0])
            self.caminfo.binning_x = rospy.get_param('camera_cfg/binning_x', 0)
            self.caminfo.binning_y = rospy.get_param('camera_cfg/binning_y', 0)
            self.caminfo.distortion_model = rospy.get_param('camera_cfg/distortion_model', "plumb_bob")
            self.caminfo.height = rospy.get_param('camera_cfg/height', 480)
            self.caminfo.width = rospy.get_param('camera_cfg/width', 640)
            self.caminfo.roi.do_rectify = rospy.get_param('camera_cfg/roi/do_rectify', False)
            self.caminfo.roi.height = rospy.get_param('camera_cfg/roi/height', 0)
            self.caminfo.roi.width = rospy.get_param('camera_cfg/roi/width', 0)
            self.caminfo.roi.x_offset = rospy.get_param('camera_cfg/roi/x_offset', 0)
            self.caminfo.roi.y_offset = rospy.get_param('camera_cfg/roi/y_offset', 0)            


    def get_app_cfg(self):

        cfg = {'haptic':{}, 'rosbag_recorder':{}, 'app':{}}

        # haptic cfg        
        indexed_tactor_functions = rospy.get_param('haptic/indexed_tactor_functions', ['far_left','left','right','far_right','forward','up','reserved','down'])
        function_to_tactor_index = {}
        for i,function in enumerate(indexed_tactor_functions):
            if function != 'reserved':
                function_to_tactor_index[function] = i
        cfg['haptic']['indexed_tactor_functions'] = indexed_tactor_functions 
        cfg['haptic']['function_to_tactor_index'] = function_to_tactor_index

        # rosbag_recorder cfg
        cfg['rosbag_recorder']['rosbag_output_dir'] = rospy.get_param('rosbag_recorder/rosbag_output_dir', '') 
        cfg['rosbag_recorder']['default_rosbag_config_dir'] = rospy.get_param('rosbag_recorder/default_rosbag_config_dir', '')

        # general app cfg
        # default dir for gui presets
        cfg['app']['default_gui_preset_file_dir'] = rospy.get_param('default_gui_preset_file_dir', '')
        # default dir for landmark definitions
        cfg['app']['default_landmark_load_dir'] = rospy.get_param('landmarks/default_landmark_load_dir', '')
        # default dir for waypoint definitions
        cfg['app']['default_waypoint_load_dir'] = rospy.get_param('landmarks/default_waypoint_load_dir', '')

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
        cfg = {'vision':{}, 'haptic':{}, 'argus':{}, 'vr':{}}
        # vision
        cfg['vision']['width'] = rospy.get_param('user_cfg/vision/width', 10)
        cfg['vision']['height'] = rospy.get_param('user_cfg/vision/height', 6)
        cfg['vision']['fov_width'] = rospy.get_param('user_cfg/vision/fov_width', 18.0)
        cfg['vision']['fov_height'] = rospy.get_param('user_cfg/vision/fov_height', 10.8)
        cfg['vision']['rotation'] = rospy.get_param('user_cfg/vision/rotation', 0)
        cfg['vision']['argus_offset_x'] = rospy.get_param('user_cfg/vision/argus_offset_x', 0)
        cfg['vision']['argus_offset_y'] = rospy.get_param('user_cfg/vision/argus_offset_y', 0)
        # haptic 
        cfg['haptic']['invert_y'] = rospy.get_param('user_cfg/haptic/invert_y', False)    
        # argus
        cfg['argus'] = {'window_settings':{}, 'DoG':{}, 'contrast_enhancement':{}}
        cfg['argus']['window_settings']['roi_width'] = rospy.get_param('user_cfg/argus/window_settings/roi_width', 264)
        cfg['argus']['window_settings']['roi_height'] = rospy.get_param('user_cfg/argus/window_settings/roi_height', 134)
        cfg['argus']['window_settings']['center_offset_x'] = rospy.get_param('user_cfg/argus/window_settings/center_offset_x', 0)
        cfg['argus']['window_settings']['center_offset_y'] = rospy.get_param('user_cfg/argus/window_settings/center_offset_y', 0)
        cfg['argus']['DoG']['weight_center'] = rospy.get_param('user_cfg/argus/DoG/weight_center', 8)
        cfg['argus']['DoG']['weight_surround'] = rospy.get_param('user_cfg/argus/DoG/weight_surround', -4)
        cfg['argus']['contrast_enhancement']['contrast_gain'] = rospy.get_param('user_cfg/argus/contrast_enhancement/contrast_gain', 2)
        cfg['argus']['contrast_enhancement']['invariant_pixel_count'] = rospy.get_param('user_cfg/argus/contrast_enhancement/invariant_pixel_count', 100)
        # vr
        cfg['vr']['display_depth'] = rospy.get_param('user_cfg/vr/display_depth', 1.0)
        cfg['vr']['blur_kernel_size'] = rospy.get_param('user_cfg/vr/blur_kernel_size', "Small")
        cfg['vr']['blur_interpolation'] = rospy.get_param('user_cfg/vr/blur_interpolation', 0.5)
        cfg['vr']['blur_downsample'] = rospy.get_param('user_cfg/vr/blur_downsample', 2)
        cfg['vr']['blur_iterations'] = rospy.get_param('user_cfg/vr/blur_iterations', 2)
        cfg['vr']['blur_gamma_correction'] = rospy.get_param('user_cfg/vr/blur_gamma_correction', False)
        return cfg
