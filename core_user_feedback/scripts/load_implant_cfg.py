import rospy

def load_implant_cfg():
    cfg = {}
    cfg["implant_pixel_w"] = rospy.get_param('implant/pixel_w', 10)
    cfg["implant_pixel_h"] = rospy.get_param('implant/pixel_h', 6)
    cfg["implant_fov_w"] = rospy.get_param('implant/fov_w', 17.9)
    cfg["implant_fov_h"] = rospy.get_param('implant/fov_h', 10.8)
    cfg["implant_rot"] = rospy.get_param('implant/rot', 0)
    cfg["implant_xoff"] = rospy.get_param('implant/xoff', 0)
    cfg["implant_yoff"] = rospy.get_param('implant/yoff', 0)
    return cfg