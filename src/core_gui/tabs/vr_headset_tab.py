# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from widget_base import WidgetBase

import rospy


################################################################################
# Main Core GUI
################################################################################

class VRHeadsetTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent
        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # fov width
        fov_width_label = QLabel("FOV Width (deg)")
        self.fov_width_dspinbox = QDoubleSpinBox()
        self.fov_width_dspinbox.setKeyboardTracking(False)
        self.fov_width_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.fov_width_dspinbox.setRange(1.0, 180.0)
        self.fov_width_dspinbox.setSingleStep(1.0)
        self.fov_width_dspinbox.setValue(18.0)
        # fov height
        fov_height_label = QLabel("FOV Height (deg)")
        self.fov_height_dspinbox = QDoubleSpinBox()
        self.fov_height_dspinbox.setKeyboardTracking(False)
        self.fov_height_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.fov_height_dspinbox.setRange(1.0, 180.0)
        self.fov_height_dspinbox.setSingleStep(1.0)
        self.fov_height_dspinbox.setValue(11.0)
        # display rotation
        display_rotation_label = QLabel("Display Rotation (deg)")
        self.display_rotation_dspinbox = QDoubleSpinBox()
        self.display_rotation_dspinbox.setKeyboardTracking(False)
        self.display_rotation_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.display_rotation_dspinbox.setRange(-90.0, 90.0)
        self.display_rotation_dspinbox.setSingleStep(5.0)
        self.display_rotation_dspinbox.setValue(0.0)
        # depth of display
        display_depth_label = QLabel("Depth of Display (m)")
        self.display_depth_dspinbox = QDoubleSpinBox()
        self.display_depth_dspinbox.setKeyboardTracking(False)
        self.display_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.display_depth_dspinbox.setRange(0.1, 5.0)
        self.display_depth_dspinbox.setSingleStep(0.1)
        self.display_depth_dspinbox.setValue(1.0)

        # blur kernal size
        self.blur_kernal_sizes = [
            'Small',
            'Medium',
            'Big',
        ]
        blur_kernal_size_label = QLabel("Blur Kernel Size")
        self.blur_kernel_size_combo = QComboBox()
        self.blur_kernel_size_combo.insertItems(0, self.blur_kernal_sizes)
        self.blur_kernel_size_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.blur_kernel_size_combo.setCurrentIndex(0)
        # blur interpolation
        blur_interpolation_label = QLabel("Blur Interpolation (0.0 - 1.0)")
        self.blur_interpolation_dspinbox = QDoubleSpinBox()
        self.blur_interpolation_dspinbox.setKeyboardTracking(False)
        self.blur_interpolation_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.blur_interpolation_dspinbox.setRange(0.0, 1.0)
        self.blur_interpolation_dspinbox.setSingleStep(0.1)
        self.blur_interpolation_dspinbox.setValue(0.5)
        # blur downsample
        blur_downsample_label = QLabel("Blur Downsample (0 - 4)")
        self.blur_downsample_spinbox = QSpinBox()
        self.blur_downsample_spinbox.setKeyboardTracking(False)
        self.blur_downsample_spinbox.valueChanged.connect(self.gui_state_changed)
        self.blur_downsample_spinbox.setRange(0, 4)
        self.blur_downsample_spinbox.setSingleStep(1)
        self.blur_downsample_spinbox.setValue(2)
        # blur iterations
        blur_iterations_label = QLabel("Blur Iterations (0 - 8)")
        self.blur_iterations_spinbox = QSpinBox()
        self.blur_iterations_spinbox.setKeyboardTracking(False)
        self.blur_iterations_spinbox.valueChanged.connect(self.gui_state_changed)
        self.blur_iterations_spinbox.setRange(0, 8)
        self.blur_iterations_spinbox.setSingleStep(1)
        self.blur_iterations_spinbox.setValue(2)
        # blur gamma correction
        self.blur_gamma_correction_checkbox = QCheckBox("Blur Gamma Correction")
        self.blur_gamma_correction_checkbox.clicked.connect(self.gui_state_changed)
        self.blur_gamma_correction_checkbox.setChecked(False)

        # widget layout
        layout = QGridLayout()
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(fov_width_label,                       0, 0, 1, 1)
        layout.addWidget(self.fov_width_dspinbox,               0, 1, 1, 1)
        layout.addWidget(fov_height_label,                      1, 0, 1, 1)
        layout.addWidget(self.fov_height_dspinbox,              1, 1, 1, 1)
        layout.addWidget(display_rotation_label,                2, 0, 1, 1)
        layout.addWidget(self.display_rotation_dspinbox,        2, 1, 1, 1)
        layout.addWidget(display_depth_label,                   3, 0, 1, 1)
        layout.addWidget(self.display_depth_dspinbox,           3, 1, 1, 1)

        layout.addWidget(blur_kernal_size_label,                4, 0, 1, 1)
        layout.addWidget(self.blur_kernel_size_combo,           4, 1, 1, 1)
        layout.addWidget(blur_interpolation_label,              5, 0, 1, 1)
        layout.addWidget(self.blur_interpolation_dspinbox,      5, 1, 1, 1)
        layout.addWidget(blur_downsample_label,                 6, 0, 1, 1)
        layout.addWidget(self.blur_downsample_spinbox,          6, 1, 1, 1)
        layout.addWidget(blur_iterations_label,                 7, 0, 1, 1)
        layout.addWidget(self.blur_iterations_spinbox,          7, 1, 1, 1)
        layout.addWidget(self.blur_gamma_correction_checkbox,   8, 0, 1, 1)
        
        self.setLayout(layout)

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        rospy.logdebug("VRHeadsetTab::gui_state_changed()")
        if self.widget_initialized:
            self.state_changed()
        rospy.logdebug("return VRHeadsetTab::gui_state_changed()")


    ### Widget Base Methods

    def set_state(self, settings):
        
        rospy.logdebug("VRHeadsetTab::set_state()")
        state_change = WidgetBase.set_state(self, settings)

        # fov width
        if settings.vr_fov_width != self.fov_width_dspinbox.value():
            self.fov_width_dspinbox.setValue(settings.vr_fov_width)
            state_change = True
        # fov height
        if settings.vr_fov_height != self.fov_height_dspinbox.value():
            self.fov_height_dspinbox.setValue(settings.vr_fov_height)
            state_change = True
        # display rotation
        if settings.vr_display_rotation != self.display_rotation_dspinbox.value():
            self.display_rotation_dspinbox.setValue(settings.vr_display_rotation)
            state_change = True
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

        rospy.logdebug("return VRHeadsetTab::set_state()")
        return state_change


    def get_state(self, settings):

        rospy.logdebug("VRHeadsetTab::get_state()")

        settings = WidgetBase.get_state(self, settings)
        
        settings.vr_fov_width = self.fov_width_dspinbox.value()
        settings.vr_fov_height = self.fov_height_dspinbox.value()
        settings.vr_display_rotation = self.display_rotation_dspinbox.value()
        settings.vr_display_depth = self.display_depth_dspinbox.value()

        settings.vr_blur_kernel_size = self.blur_kernel_size_combo.currentText()
        settings.vr_blur_interpolation = self.blur_interpolation_dspinbox.value()
        settings.vr_blur_downsample = self.blur_downsample_spinbox.value()
        settings.vr_blur_iterations = self.blur_iterations_spinbox.value()
        settings.vr_blur_gamma_correction = self.blur_gamma_correction_checkbox.isChecked()

        rospy.logdebug("return VRHeadsetTab::set_state()")

        return settings
