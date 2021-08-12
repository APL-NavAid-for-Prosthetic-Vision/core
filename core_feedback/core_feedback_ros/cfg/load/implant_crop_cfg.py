import rospy
from sensor_msgs.msg import CameraInfo


def implant_crop_cfg():
    cfg = {'camera':{'roi':{}}, 'implant':{}}
    cfg['camera']['D'] = rospy.get_param('implant_crop/camera/D', [-0.0556810162961483, 0.06488396972417831, -0.00011719269241439179, 0.0005798974307253957, -0.02030332386493683])
    cfg['camera']['K'] = rospy.get_param('implant_crop/camera/K', [417.6982421875, 0.0, 423.0746154785156, 0.0, 417.4208984375, 250.03692626953125, 0.0, 0.0, 1.0])
    cfg['camera']['P'] = rospy.get_param('implant_crop/camera/P', [417.6982421875, 0.0, 423.0746154785156, 0.0, 0.0, 417.4208984375, 250.03692626953125, 0.0, 0.0, 0.0, 1.0, 0.0])
    cfg['camera']['R'] = rospy.get_param('implant_crop/camera/R', [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0])
    cfg['camera']['binning_x'] = rospy.get_param('implant_crop/camera/binning_x', 0)
    cfg['camera']['binning_y'] = rospy.get_param('implant_crop/camera/binning_y', 0)
    cfg['camera']['distortion_model'] = rospy.get_param('implant_crop/camera/distortion_model', "plumb_bob")
    cfg['camera']['height'] = rospy.get_param('implant_crop/camera/height', 848)
    cfg['camera']['roi']['do_rectify'] = rospy.get_param('implant_crop/camera/roi/do_rectify', False)
    cfg['camera']['roi']['height'] = rospy.get_param('implant_crop/camera/roi/height', 0)
    cfg['camera']['roi']['width'] = rospy.get_param('implant_crop/camera/roi/width', 0)
    cfg['camera']['roi']['x_offset'] = rospy.get_param('implant_crop/camera/roi/x_offset', 0)
    cfg['camera']['roi']['y_offset'] = rospy.get_param('implant_crop/camera/roi/y_offset', 0)
    cfg['camera']['width'] = rospy.get_param('implant_crop/camera/width', 480)
    cfg['implant']['fov_h'] = rospy.get_param('implant_crop/implant/fov_h', 10.8)
    cfg['implant']['fov_w'] = rospy.get_param('implant_crop/implant/fov_w', 17.9)
    cfg['implant']['pixel_h'] = rospy.get_param('implant_crop/implant/pixel_h', 6)
    cfg['implant']['pixel_w'] = rospy.get_param('implant_crop/implant/pixel_w', 10)
    cfg['implant']['rot'] = rospy.get_param('implant_crop/implant/rot', 0)
    cfg['implant']['xoff'] = rospy.get_param('implant_crop/implant/xoff', 0)
    cfg['implant']['yoff'] = rospy.get_param('implant_crop/implant/yoff', 0)
    return cfg


def cfg_to_caminfo(cfg):
    caminfo = CameraInfo()
    caminfo.D = cfg['camera']['D']
    caminfo.K = cfg['camera']['K']
    caminfo.P = cfg['camera']['P']
    caminfo.R = cfg['camera']['R']
    caminfo.binning_x = cfg['camera']['binning_x']
    caminfo.binning_y = cfg['camera']['binning_y']
    caminfo.distortion_model = cfg['camera']['distortion_model']
    caminfo.height = cfg['camera']['height']
    caminfo.roi.do_rectify = cfg['camera']['roi']['do_rectify']
    caminfo.roi.height = cfg['camera']['roi']['height']
    caminfo.roi.width = cfg['camera']['roi']['width']
    caminfo.roi.x_offset = cfg['camera']['roi']['x_offset']
    caminfo.roi.y_offset = cfg['camera']['roi']['y_offset']
    caminfo.width = cfg['camera']['width']
    return caminfo