import rospy
from sensor_msgs.msg import CameraInfo


def get_caminfo():
    """
    Return camera info using the ROS CameraInfo message type
    """
    caminfo = CameraInfo()
    caminfo.D = rospy.get_param('camera_cfg/D', [-0.0556810162961483, 0.06488396972417831, -0.00011719269241439179, 0.0005798974307253957, -0.02030332386493683])
    caminfo.K = rospy.get_param('camera_cfg/K', [417.6982421875, 0.0, 423.0746154785156, 0.0, 417.4208984375, 250.03692626953125, 0.0, 0.0, 1.0])
    caminfo.P = rospy.get_param('camera_cfg/P', [417.6982421875, 0.0, 423.0746154785156, 0.0, 0.0, 417.4208984375, 250.03692626953125, 0.0, 0.0, 0.0, 1.0, 0.0])
    caminfo.R = rospy.get_param('camera_cfg/R', [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0])
    caminfo.binning_x = rospy.get_param('camera_cfg/binning_x', 0)
    caminfo.binning_y = rospy.get_param('camera_cfg/binning_y', 0)
    caminfo.distortion_model = rospy.get_param('camera_cfg/distortion_model', "plumb_bob")
    caminfo.height = rospy.get_param('camera_cfg/height', 848)
    caminfo.width = rospy.get_param('camera_cfg/width', 480)
    caminfo.roi.do_rectify = rospy.get_param('camera_cfg/roi/do_rectify', False)
    caminfo.roi.height = rospy.get_param('camera_cfg/roi/height', 0)
    caminfo.roi.width = rospy.get_param('camera_cfg/roi/width', 0)
    caminfo.roi.x_offset = rospy.get_param('camera_cfg/roi/x_offset', 0)
    caminfo.roi.y_offset = rospy.get_param('camera_cfg/roi/y_offset', 0)
    return caminfo
    

def get_user_cfg():
    """
    Return user configuration as a dictionary
    """
    cfg = {'implant':{}, 'argus_filters':{}}

    cfg['implant']['width'] = rospy.get_param('user_cfg/implant/width', 10)    
    cfg['implant']['height'] = rospy.get_param('user_cfg/implant/height', 6)
    cfg['implant']['fov_w'] = rospy.get_param('user_cfg/implant/fov_w', 17.9)
    cfg['implant']['fov_h'] = rospy.get_param('user_cfg/implant/fov_h', 10.8)    
    cfg['implant']['patient_rotation'] = rospy.get_param('user_cfg/implant/patient_rotation', 0)
    cfg['implant']['patient_offset_x'] = rospy.get_param('user_cfg/implant/patient_offset_x', 0)
    cfg['implant']['patient_offset_y'] = rospy.get_param('user_cfg/implant/patient_offset_y', 0)
    
    cfg['argus_filters'] = {'DoG':{}, 'contrast_enhancement':{}}
    cfg['argus_filters']['DoG']['weight_center'] = rospy.get_param('user_cfg/argus_filters/DoG/weight_center', 8)
    cfg['argus_filters']['DoG']['weight_surround'] = rospy.get_param('user_cfg/argus_filters/DoG/weight_surround', -4)
    cfg['argus_filters']['contrast_enhancement']['contrast_gain'] = rospy.get_param('user_cfg/argus_filters/contrast_enhancement/contrast_gain', 2)
    cfg['argus_filters']['contrast_enhancement']['invariant_pixel_count'] = rospy.get_param('user_cfg/argus_filters/contrast_enhancement/invariant_pixel_count', 100)
    
    return cfg
