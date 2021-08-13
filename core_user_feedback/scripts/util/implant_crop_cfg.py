import rospy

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
