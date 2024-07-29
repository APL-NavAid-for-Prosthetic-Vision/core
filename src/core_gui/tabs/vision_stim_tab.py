#!/usr/bin/env python

from screeninfo import get_monitors

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from widget_base import WidgetBase
from core.srv import GUISettingsRequest, GUISettingsResponse
from core.msg import ArgusWindowSettings

import rospy


class VisionStimTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent

        self.pub_argus_window_settings = rospy.Publisher("/feedback/argus_window_settings", ArgusWindowSettings, queue_size=1)

        self.build_widget()

        self.argus_window_settings_changed()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # Vision Settings
        # width
        width_label = QLabel("Image Width (pix)")
        self.width_spinbox = QSpinBox()
        self.width_spinbox.setKeyboardTracking(False)
        self.width_spinbox.setRange(1, 1000)
        self.width_spinbox.setSingleStep(1)
        self.width_spinbox.setValue(10)
        self.width_spinbox.valueChanged.connect(self.gui_state_changed)
        # height
        height_label = QLabel("Image Height (pix)")
        self.height_spinbox = QSpinBox()
        self.height_spinbox.setKeyboardTracking(False)
        self.height_spinbox.setRange(1, 1000)
        self.height_spinbox.setSingleStep(1)
        self.height_spinbox.setValue(6)
        self.height_spinbox.valueChanged.connect(self.gui_state_changed)
        # fov width
        fov_width_label = QLabel("FOV Width (deg)")
        self.fov_width_dspinbox = QDoubleSpinBox()
        self.fov_width_dspinbox.setKeyboardTracking(False)
        self.fov_width_dspinbox.setRange(1.0, 180.0)
        self.fov_width_dspinbox.setSingleStep(1.0)
        self.fov_width_dspinbox.setValue(18.0)
        self.fov_width_dspinbox.valueChanged.connect(self.gui_state_changed)
        # fov height
        fov_height_label = QLabel("FOV Height (deg)")
        self.fov_height_dspinbox = QDoubleSpinBox()
        self.fov_height_dspinbox.setKeyboardTracking(False)
        self.fov_height_dspinbox.setRange(1.0, 180.0)
        self.fov_height_dspinbox.setSingleStep(1.0)
        self.fov_height_dspinbox.setValue(10.8)
        self.fov_height_dspinbox.valueChanged.connect(self.gui_state_changed)
        # rotation
        rotation_label = QLabel("Image Rotation (deg)")
        self.rotation_dspinbox = QDoubleSpinBox()
        self.rotation_dspinbox.setKeyboardTracking(False)
        self.rotation_dspinbox.setRange(-90.0, 90.0)
        self.rotation_dspinbox.setSingleStep(5.0)
        self.rotation_dspinbox.setValue(0.0)
        self.rotation_dspinbox.valueChanged.connect(self.gui_state_changed)
        # layout
        vision_layout = QGridLayout()
        vision_layout.addWidget(width_label,                0, 0, 1, 1)
        vision_layout.addWidget(self.width_spinbox,         0, 1, 1, 1)
        vision_layout.addWidget(height_label,               0, 2, 1, 1)
        vision_layout.addWidget(self.height_spinbox,        0, 3, 1, 1)
        vision_layout.addWidget(fov_width_label,            1, 0, 1, 1)
        vision_layout.addWidget(self.fov_width_dspinbox,    1, 1, 1, 1)
        vision_layout.addWidget(fov_height_label,           1, 2, 1, 1)
        vision_layout.addWidget(self.fov_height_dspinbox,   1, 3, 1, 1)
        vision_layout.addWidget(rotation_label,             2, 0, 1, 1)
        vision_layout.addWidget(self.rotation_dspinbox,     2, 1, 1, 1)
        vision_group = QGroupBox("Stimulation Image")
        vision_group.setLayout(vision_layout)

        # VR Settings
        # depth of display
        display_depth_label = QLabel("Display Depth (m)")
        self.display_depth_dspinbox = QDoubleSpinBox()
        self.display_depth_dspinbox.setKeyboardTracking(False)
        self.display_depth_dspinbox.setRange(0.1, 5.0)
        self.display_depth_dspinbox.setSingleStep(0.1)
        self.display_depth_dspinbox.setValue(1.0)
        self.display_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        # blur kernal size
        self.blur_kernal_sizes = [
            'Small',
            'Medium',
            'Big'
        ]
        blur_kernal_size_label = QLabel("Blur Kernel Size")
        self.blur_kernel_size_combo = QComboBox()
        self.blur_kernel_size_combo.insertItems(0, self.blur_kernal_sizes)
        self.blur_kernel_size_combo.setCurrentIndex(0)
        self.blur_kernel_size_combo.currentIndexChanged.connect(self.gui_state_changed)
        # blur interpolation
        blur_interpolation_label = QLabel("Blur Interpolation (0.0 - 1.0)")
        self.blur_interpolation_dspinbox = QDoubleSpinBox()
        self.blur_interpolation_dspinbox.setKeyboardTracking(False)
        self.blur_interpolation_dspinbox.setRange(0.0, 1.0)
        self.blur_interpolation_dspinbox.setSingleStep(0.1)
        self.blur_interpolation_dspinbox.setValue(0.5)
        self.blur_interpolation_dspinbox.valueChanged.connect(self.gui_state_changed)
        # blur downsample
        blur_downsample_label = QLabel("Blur Downsample (0 - 4)")
        self.blur_downsample_spinbox = QSpinBox()
        self.blur_downsample_spinbox.setKeyboardTracking(False)
        self.blur_downsample_spinbox.setRange(0, 4)
        self.blur_downsample_spinbox.setSingleStep(1)
        self.blur_downsample_spinbox.setValue(2)
        self.blur_downsample_spinbox.valueChanged.connect(self.gui_state_changed)
        # blur iterations
        blur_iterations_label = QLabel("Blur Iterations (0 - 8)")
        self.blur_iterations_spinbox = QSpinBox()
        self.blur_iterations_spinbox.setKeyboardTracking(False)
        self.blur_iterations_spinbox.setRange(0, 8)
        self.blur_iterations_spinbox.setSingleStep(1)
        self.blur_iterations_spinbox.setValue(2)
        self.blur_iterations_spinbox.valueChanged.connect(self.gui_state_changed)
        # blur gamma correction
        self.blur_gamma_correction_checkbox = QCheckBox("Blur Gamma Correction")
        self.blur_gamma_correction_checkbox.setChecked(False)
        self.blur_gamma_correction_checkbox.clicked.connect(self.gui_state_changed)
        # layout
        vr_layout = QGridLayout()
        vr_layout.addWidget(display_depth_label,                   0, 0, 1, 1)
        vr_layout.addWidget(self.display_depth_dspinbox,           0, 1, 1, 1)
        vr_layout.addWidget(blur_kernal_size_label,                1, 0, 1, 1)
        vr_layout.addWidget(self.blur_kernel_size_combo,           1, 1, 1, 1)
        vr_layout.addWidget(blur_interpolation_label,              2, 0, 1, 1)
        vr_layout.addWidget(self.blur_interpolation_dspinbox,      2, 1, 1, 1)
        vr_layout.addWidget(blur_downsample_label,                 3, 0, 1, 1)
        vr_layout.addWidget(self.blur_downsample_spinbox,          3, 1, 1, 1)
        vr_layout.addWidget(blur_iterations_label,                 4, 0, 1, 1)
        vr_layout.addWidget(self.blur_iterations_spinbox,          4, 1, 1, 1)
        vr_layout.addWidget(self.blur_gamma_correction_checkbox,   5, 0, 1, 1)
        vr_group = QGroupBox("VR Headset")
        vr_group.setLayout(vr_layout)

        # Argus Settings

        monitors = get_monitors()
        monitor = monitors[-1]
        # Defaults: window ROI size for 720 x 480 screen resolution (experimentally determined)
        window_roi_width = int(rospy.get_param('user_cfg/argus/window_settings/roi_width', 0.3653 * monitor.width))
        window_roi_height = int(rospy.get_param('user_cfg/argus/window_settings/roi_height', 0.2798 * monitor.height))
        center_offset_x = int(rospy.get_param('user_cfg/argus/window_settings/center_offset_x', 0))
        center_offset_y = int(rospy.get_param('user_cfg/argus/window_settings/center_offset_y', 0))

        # display window group
        # ROI width
        roi_width_label = QLabel("Window ROI Width")
        self.roi_width_spinbox = QSpinBox()
        self.roi_width_spinbox.setKeyboardTracking(False)
        self.roi_width_spinbox.setRange(0, 1200)
        self.roi_width_spinbox.setSingleStep(2)
        self.roi_width_spinbox.setValue(window_roi_width)
        self.roi_width_spinbox.valueChanged.connect(self.argus_window_settings_changed)
        # ROI height
        roi_height_label = QLabel("Window ROI Height")
        self.roi_height_spinbox = QSpinBox()
        self.roi_height_spinbox.setKeyboardTracking(False)
        self.roi_height_spinbox.setRange(0, 1200)
        self.roi_height_spinbox.setSingleStep(2)
        self.roi_height_spinbox.setValue(window_roi_height)
        self.roi_height_spinbox.valueChanged.connect(self.argus_window_settings_changed)
        # center offset x
        center_offset_x_label = QLabel("Window Center Offset X")
        self.center_offset_x_spinbox = QSpinBox()
        self.center_offset_x_spinbox.setKeyboardTracking(False)
        self.center_offset_x_spinbox.setRange(-1200, 1200)
        self.center_offset_x_spinbox.setSingleStep(1)
        self.center_offset_x_spinbox.setValue(center_offset_x)
        self.center_offset_x_spinbox.valueChanged.connect(self.argus_window_settings_changed)
        # center offset y
        center_offset_y_label = QLabel("Window Center Offset Y")
        self.center_offset_y_spinbox = QSpinBox()
        self.center_offset_y_spinbox.setKeyboardTracking(False)
        self.center_offset_y_spinbox.setRange(-1200, 1200)
        self.center_offset_y_spinbox.setSingleStep(1)
        self.center_offset_y_spinbox.setValue(center_offset_y)
        self.center_offset_y_spinbox.valueChanged.connect(self.argus_window_settings_changed)
        # group layout
        window_settings_layout = QGridLayout()
        window_settings_layout.addWidget(roi_width_label,           0, 0, 1, 1)
        window_settings_layout.addWidget(self.roi_width_spinbox,    0, 1, 1, 1)
        window_settings_layout.addWidget(roi_height_label,          0, 2, 1, 1)
        window_settings_layout.addWidget(self.roi_height_spinbox,   0, 3, 1, 1)
        window_settings_layout.addWidget(center_offset_x_label,         1, 0, 1, 1)
        window_settings_layout.addWidget(self.center_offset_x_spinbox,  1, 1, 1, 1)
        window_settings_layout.addWidget(center_offset_y_label,         1, 2, 1, 1)
        window_settings_layout.addWidget(self.center_offset_y_spinbox,  1, 3, 1, 1)
        window_settings_group = QGroupBox("Window Settings for Argus Video Interface")
        window_settings_group.setLayout(window_settings_layout)

        # patient x offset
        offset_desc1 = QLabel("pixel offset of center of stimulation ROI with respect to center of Argus II camera image")
        offset_desc2 = QLabel("(set in CFS - clinical fitting system)")
        x_offset_label = QLabel("Patient Offset X")
        self.x_offset_spinbox = QSpinBox()
        self.x_offset_spinbox.setKeyboardTracking(False)
        self.x_offset_spinbox.setRange(0, 400)
        self.x_offset_spinbox.setSingleStep(1)
        self.x_offset_spinbox.setValue(0)
        self.x_offset_spinbox.setEnabled(False)
        self.x_offset_spinbox.valueChanged.connect(self.gui_state_changed)
        # patient y offset
        y_offset_label = QLabel("Patient Offset Y")
        self.y_offset_spinbox = QSpinBox()
        self.y_offset_spinbox.setKeyboardTracking(False)
        self.y_offset_spinbox.setRange(0, 400)
        self.y_offset_spinbox.setSingleStep(1)
        self.y_offset_spinbox.setValue(0)
        self.y_offset_spinbox.setEnabled(False)
        self.y_offset_spinbox.valueChanged.connect(self.gui_state_changed)

        # Contrast Enhancement Filter Group
        # contrast gain
        ce_contrast_gain_desc = QLabel("(valid range [2,10]) contrast gain, set to 2 for min contrast (cannot turn off)")
        ce_contrast_gain_label = QLabel("Contrast Gain")
        self.ce_contrast_gain_spinbox = QSpinBox()
        self.ce_contrast_gain_spinbox.setKeyboardTracking(False)
        self.ce_contrast_gain_spinbox.setRange(2, 10)
        self.ce_contrast_gain_spinbox.setSingleStep(1)
        self.ce_contrast_gain_spinbox.setValue(2)
        self.ce_contrast_gain_spinbox.valueChanged.connect(self.gui_state_changed)
        # invariant pixel count
        ce_invariant_pixel_count_desc1 = QLabel("(valid range [1,240]) pixel count at which to set the invariant brightness level")
        ce_invariant_pixel_count_desc2 = QLabel("(pixels ordered by brightness; set in CFS - clinical fitting system)")
        ce_invariant_pixel_count_label = QLabel("Invariant Pixel Count")
        self.ce_invariant_pixel_count_spinbox = QSpinBox()
        self.ce_invariant_pixel_count_spinbox.setKeyboardTracking(False)
        self.ce_invariant_pixel_count_spinbox.setRange(1, 240)
        self.ce_invariant_pixel_count_spinbox.setSingleStep(1)
        self.ce_invariant_pixel_count_spinbox.setValue(100)
        self.ce_invariant_pixel_count_spinbox.valueChanged.connect(self.gui_state_changed)
        # group layout
        ce_layout = QGridLayout()
        ce_layout.addWidget(ce_contrast_gain_label,         0, 0, 1, 1)
        ce_layout.addWidget(self.ce_contrast_gain_spinbox,  0, 1, 1, 1)
        ce_layout.addWidget(ce_contrast_gain_desc,          1, 0, 1, 2)
        ce_layout.addWidget(ce_invariant_pixel_count_label, 2, 0, 1, 1)
        ce_layout.addWidget(self.ce_invariant_pixel_count_spinbox,  2, 1, 1, 1)
        ce_layout.addWidget(ce_invariant_pixel_count_desc1, 3, 0, 1, 2)
        ce_layout.addWidget(ce_invariant_pixel_count_desc2, 4, 0, 1, 2)
        ce_group = QGroupBox("Contrast Enhancement Filter")
        ce_group.setLayout(ce_layout)

        # Difference of Gaussian Filter Group
        # weight center
        dog_weight_center_desc = QLabel("weight of center Gaussian kernel (fixed spread of 0.7)")
        dog_weight_center_label = QLabel("Weight Center")
        self.dog_weight_center_spinbox = QSpinBox()
        self.dog_weight_center_spinbox.setKeyboardTracking(False)
        self.dog_weight_center_spinbox.setRange(-100, 100)
        self.dog_weight_center_spinbox.setSingleStep(1)
        self.dog_weight_center_spinbox.setValue(8)
        self.dog_weight_center_spinbox.valueChanged.connect(self.gui_state_changed)
        # weight surround
        dog_weight_surround_desc = QLabel("weight of surround Gaussian kernel (fixed spread of 2.1)")
        dog_weight_surround_label = QLabel("Weight Surround")
        self.dog_weight_surround_spinbox = QSpinBox()
        self.dog_weight_surround_spinbox.setKeyboardTracking(False)
        self.dog_weight_surround_spinbox.setRange(-100, 100)
        self.dog_weight_surround_spinbox.setSingleStep(1)
        self.dog_weight_surround_spinbox.setValue(-4)
        self.dog_weight_surround_spinbox.valueChanged.connect(self.gui_state_changed)
        # group layout
        dog_layout = QGridLayout()
        dog_layout.addWidget(dog_weight_center_label,           0, 0, 1, 1)
        dog_layout.addWidget(self.dog_weight_center_spinbox,    0, 1, 1, 1)
        dog_layout.addWidget(dog_weight_center_desc,            1, 0, 1, 2)
        dog_layout.addWidget(dog_weight_surround_label,         2, 0, 1, 1)
        dog_layout.addWidget(self.dog_weight_surround_spinbox,  2, 1, 1, 1)
        dog_layout.addWidget(dog_weight_surround_desc,          3, 0, 1, 2)
        dog_group = QGroupBox("Difference of Gaussian Filter")
        dog_group.setLayout(dog_layout)

        # argus layout
        argus_layout = QGridLayout()
        argus_layout.addWidget(window_settings_group,   0, 0, 1, 4)
        argus_layout.addWidget(x_offset_label,          1, 0, 1, 1)
        argus_layout.addWidget(self.x_offset_spinbox,   1, 1, 1, 1)
        argus_layout.addWidget(y_offset_label,          1, 2, 1, 1)
        argus_layout.addWidget(self.y_offset_spinbox,   1, 3, 1, 1)
        argus_layout.addWidget(offset_desc1,            2, 0, 1, 4)
        argus_layout.addWidget(offset_desc2,            3, 0, 1, 4)
        argus_layout.addWidget(ce_group,                4, 0, 1, 4)
        argus_layout.addWidget(dog_group,               5, 0, 1, 4)
        argus_group = QGroupBox("Argus II Settings")
        argus_group.setLayout(argus_layout)

        # main layout
        layout = QGridLayout()
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(vision_group,  0, 0, 1, 1)
        layout.addWidget(vr_group,      1, 0, 1, 1)
        layout.addWidget(argus_group,   2, 0, 1, 1)
        self.setLayout(layout)

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def argus_window_settings_changed(self):
        
        # These settings are handled indpendently from the gui_state_changed() mechanism
        # used by the other GUI settings

        if self.widget_initialized:

            msg = ArgusWindowSettings()

            msg.roi_width = self.roi_width_spinbox.value()
            msg.roi_height = self.roi_height_spinbox.value()
            msg.center_offset_x = self.center_offset_x_spinbox.value()
            msg.center_offset_y = self.center_offset_y_spinbox.value()

            self.pub_argus_window_settings.publish(msg)


    @pyqtSlot()
    def gui_state_changed(self):
        rospy.logdebug("VisionStimTab::gui_state_changed()")
        if self.widget_initialized:
            self.state_changed()
        rospy.logdebug("return VisionStimTab::gui_state_changed()")


    ### Widget Base Methods

    def set_state(self, settings: GUISettingsResponse):
        
        rospy.logdebug("VisionStimTab::set_state()")
        state_change = WidgetBase.set_state(self, settings)

        # Vision Stimulation Settings
        # width
        if settings.vision_width != self.width_spinbox.value():
            self.width_spinbox.setValue(settings.vision_width)
            state_change = True
        # height
        if settings.vision_height != self.height_spinbox.value():
            self.height_spinbox.setValue(settings.vision_height)
            state_change = True
        # fov width
        if settings.vision_fov_width != self.fov_width_dspinbox.value():
            self.fov_width_dspinbox.setValue(settings.vision_fov_width)
            state_change = True
        # fov height
        if settings.vision_fov_height != self.fov_height_dspinbox.value():
            self.fov_height_dspinbox.setValue(settings.vision_fov_height)
            state_change = True
        # rotation
        if settings.vision_rotation != self.rotation_dspinbox.value():
            self.rotation_dspinbox.setValue(settings.vision_rotation)
            state_change = True
        
        # VR Settings
        # display depth
        if settings.vr_display_depth != self.display_depth_dspinbox.value():
            self.display_depth_dspinbox.setValue(settings.vr_display_depth)
            state_change = True
        # blur kernel size
        if settings.vr_blur_kernel_size != self.blur_kernel_size_combo.currentText():
            self.blur_kernel_size_combo.setCurrentText(settings.vr_blur_kernel_size)
            state_change = True
        # blur interpolation
        if settings.vr_blur_interpolation != self.blur_interpolation_dspinbox.value():
            self.blur_interpolation_dspinbox.setValue(settings.vr_blur_interpolation)
            state_change = True
        # blur downsample
        if settings.vr_blur_downsample != self.blur_downsample_spinbox.value():
            self.blur_downsample_spinbox.setValue(settings.vr_blur_downsample)
            state_change = True
        # blur iterations
        if settings.vr_blur_iterations != self.blur_iterations_spinbox.value():
            self.blur_iterations_spinbox.setValue(settings.vr_blur_iterations)
            state_change = True
        # blur gamma correction
        if settings.vr_blur_gamma_correction != self.blur_gamma_correction_checkbox.isChecked():
            self.blur_gamma_correction_checkbox.setChecked(settings.vr_blur_gamma_correction)
            state_change = True

        # Argus Settings
        # offset x
        if settings.argus_offset_x != self.x_offset_spinbox.value():
            self.x_offset_spinbox.setValue(settings.argus_offset_x)
            state_change = True
        # offset y
        if settings.argus_offset_y != self.y_offset_spinbox.value():
            self.y_offset_spinbox.setValue(settings.argus_offset_y)
            state_change = True
        # DoG weight center
        if settings.argus_filter_dog_weight_center != self.dog_weight_center_spinbox.value():
            self.dog_weight_center_spinbox.setValue(settings.argus_filter_dog_weight_center)
            state_change = True
        # DoG weight surround
        if settings.argus_filter_dog_weight_surround != self.dog_weight_surround_spinbox.value():
            self.dog_weight_surround_spinbox.setValue(settings.argus_filter_dog_weight_surround)
            state_change = True
        # CE contrast gain
        if settings.argus_filter_ce_contrast_gain != self.ce_contrast_gain_spinbox.value():
            self.ce_contrast_gain_spinbox.setValue(settings.argus_filter_ce_contrast_gain)
            state_change = True
        # CE invariant pixel count
        if settings.argus_filter_ce_invariant_pixel_count != self.ce_invariant_pixel_count_spinbox.value():
            self.ce_invariant_pixel_count_spinbox.setValue(settings.argus_filter_ce_invariant_pixel_count)
            state_change = True

        rospy.logdebug("return VisionStimTab::set_state()")
        return state_change


    def get_state(self, settings: GUISettingsRequest):

        rospy.logdebug("VisionStimTab::get_state()")

        settings = WidgetBase.get_state(self, settings)

        # Vision Stimulation Settings
        settings.vision_width = self.width_spinbox.value()
        settings.vision_height = self.height_spinbox.value()
        settings.vision_fov_width = self.fov_width_dspinbox.value()
        settings.vision_fov_height = self.fov_height_dspinbox.value()
        settings.vision_rotation = self.rotation_dspinbox.value()

        # VR Settings
        settings.vr_display_depth = self.display_depth_dspinbox.value()
        settings.vr_blur_kernel_size = self.blur_kernel_size_combo.currentText()
        settings.vr_blur_interpolation = self.blur_interpolation_dspinbox.value()
        settings.vr_blur_downsample = self.blur_downsample_spinbox.value()
        settings.vr_blur_iterations = self.blur_iterations_spinbox.value()
        settings.vr_blur_gamma_correction = self.blur_gamma_correction_checkbox.isChecked()

        # Argus Settings
        settings.argus_offset_x = self.x_offset_spinbox.value()
        settings.argus_offset_y = self.y_offset_spinbox.value()
        settings.argus_filter_dog_weight_center = self.dog_weight_center_spinbox.value()
        settings.argus_filter_dog_weight_surround = self.dog_weight_surround_spinbox.value()
        settings.argus_filter_ce_contrast_gain = self.ce_contrast_gain_spinbox.value()
        settings.argus_filter_ce_invariant_pixel_count = self.ce_invariant_pixel_count_spinbox.value()

        rospy.logdebug("return VisionStimTab::set_state()")

        return settings
