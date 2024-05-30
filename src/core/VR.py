from core.AppCfg import AppCfg
from core.msg import VRSettings

################################################################################
# Routines for working with the region of interest
# that is mapped to the Argus implant from the camera input images
################################################################################

class VR:
    '''
    VR Settings
    '''

    # Initializer
    def __init__(self):

        self.set_cfg()


    def set_cfg(self):
        """
        Load configuration from ROS parameters and compute
        derived configuration values
        """

        # get settings from ROS parameters
        app_cfg = AppCfg()
        userinfo = app_cfg.get_user_cfg()

        # initialize parameters
        # general vision settings
        self.width = userinfo['vision']['width']
        self.height = userinfo['vision']['height']
        self.fov_width = userinfo['vision']['fov_width']
        self.fov_height = userinfo['vision']['fov_height']
        self.rotation = userinfo['vision']['rotation']
        # vr only settings
        self.display_depth = userinfo['vr']['display_depth']
        self.blur_kernel_size = userinfo['vr']['blur_kernel_size']
        self.blur_interpolation = userinfo['vr']['blur_interpolation']
        self.blur_downsample = userinfo['vr']['blur_downsample']
        self.blur_iterations = userinfo['vr']['blur_iterations']
        self.blur_gamma_correction = userinfo['vr']['blur_gamma_correction']



    def set_vr_parameters(self, **kwargs):

        settings_changed = False

        # general vision settings
        if 'width' in kwargs:
            if self.width != kwargs['width']:
                self.width = kwargs['width']
                settings_changed = True
        if 'height' in kwargs:
            if self.height != kwargs['height']:
                self.height = kwargs['height']
                settings_changed = True
        if 'fov_width' in kwargs:
            if self.fov_width != kwargs['fov_width']:
                self.fov_width = kwargs['fov_width']
                settings_changed = True
        if 'fov_height' in kwargs:
            if self.fov_height != kwargs['fov_height']:
                self.fov_height = kwargs['fov_height']
                settings_changed = True
        if 'rotation' in kwargs:
            if self.rotation != kwargs['rotation']:
                self.rotation = kwargs['rotation']
                settings_changed = True

        # vr only settings
        if 'display_depth' in kwargs:
            if self.display_depth != kwargs['display_depth']:
                self.display_depth = kwargs['display_depth']
                settings_changed = True
        if 'blur_kernel_size' in kwargs:
            if self.blur_kernel_size != kwargs['blur_kernel_size']:
                self.blur_kernel_size = kwargs['blur_kernel_size']
                settings_changed = True
        if 'blur_interpolation' in kwargs:
            if self.blur_interpolation != kwargs['blur_interpolation']:
                self.blur_interpolation = kwargs['blur_interpolation']
                settings_changed = True
        if 'blur_downsample' in kwargs:
            if self.blur_downsample != kwargs['blur_downsample']:
                self.blur_downsample = kwargs['blur_downsample']
                settings_changed = True
        if 'blur_iterations' in kwargs:
            if self.blur_iterations != kwargs['blur_iterations']:
                self.blur_iterations = kwargs['blur_iterations']
                settings_changed = True
        if 'blur_gamma_correction' in kwargs:
            if self.blur_gamma_correction != kwargs['blur_gamma_correction']:
                self.blur_gamma_correction = kwargs['blur_gamma_correction']
                settings_changed = True
        
        return settings_changed


    def get_vr_settings_msg(self):
        
        msg = VRSettings()
        msg.width = self.width
        msg.height = self.height
        msg.fov_width = self.fov_width
        msg.fov_height = self.fov_height
        msg.rotation = self.rotation
        msg.display_depth = self.display_depth
        msg.blur_kernel_size = self.blur_kernel_size
        msg.blur_interpolation = self.blur_interpolation
        msg.blur_downsample = self.blur_downsample
        msg.blur_iterations = self.blur_iterations
        msg.blur_gamma_correction = self.blur_gamma_correction
        
        return msg