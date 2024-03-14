# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase
from core.srv import GUISettingsRequest


class FeedbackSettingsGroup(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self)
        #QGroupBox.__init__(self, "Feedback Settings")

        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # vision feedback
        # vision enable
        self.vision_enable_checkbox = QCheckBox("Vision Enable")        
        self.vision_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.vision_enable_checkbox.setChecked(True)
        # remove ground
        self.vision_remove_ground_checkbox = QCheckBox("Remove Ground")
        self.vision_remove_ground_checkbox.clicked.connect(self.gui_state_changed)
        self.vision_remove_ground_checkbox.setChecked(True)
        # mode
        self.vision_modes = [            
            'Depth',
            'Argus',
            'Obstacle',
            'Passthrough',
            'None'
        ]
        vision_mode_label = QLabel("Mode")
        self.vision_mode_combo = QComboBox()
        self.vision_mode_combo.insertItems(0, self.vision_modes)
        self.vision_mode_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.vision_mode_combo.setCurrentIndex(0)
        # min depth
        min_depth_label = QLabel("Min Depth (m)")
        self.min_depth_dspinbox = QDoubleSpinBox()
        self.min_depth_dspinbox.setKeyboardTracking(False) # don't emit change signals while typing (i.e., wait for "enter" or focus change)
        self.min_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.min_depth_dspinbox.setRange(1., 20.)
        self.min_depth_dspinbox.setSingleStep(0.1)
        self.min_depth_dspinbox.setValue(1.)
        # max depth
        max_depth_label = QLabel("Max Depth (m)")
        self.max_depth_dspinbox = QDoubleSpinBox()
        self.max_depth_dspinbox.setKeyboardTracking(False) # don't emit change signals while typing (i.e., wait for "enter" or focus change)
        self.max_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.max_depth_dspinbox.setRange(1., 20.)
        self.max_depth_dspinbox.setSingleStep(0.1)
        self.max_depth_dspinbox.setValue(4.)

        # foreground max intensity
        foreground_max_intensity_label = QLabel("Max Intensity")
        self.foreground_max_intensity_spinbox = QSpinBox()
        self.foreground_max_intensity_spinbox.setKeyboardTracking(False)
        self.foreground_max_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.foreground_max_intensity_spinbox.setMaximum(255)
        self.foreground_max_intensity_spinbox.setValue(205)  
        # foreground min intensity
        foreground_min_intensity_label = QLabel("Min Intensity")
        self.foreground_min_intensity_spinbox = QSpinBox()
        self.foreground_min_intensity_spinbox.setKeyboardTracking(False)
        self.foreground_min_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.foreground_min_intensity_spinbox.setMaximum(255)
        self.foreground_min_intensity_spinbox.setValue(55)
        # background intensity
        background_intensity_label = QLabel("Background Int")
        self.background_intensity_spinbox = QSpinBox()
        self.background_intensity_spinbox.setKeyboardTracking(False)
        self.background_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.background_intensity_spinbox.setMaximum(255)
        self.background_intensity_spinbox.setValue(13)
        # cueing outside fov
        self.cueing_outside_fov_checkbox = QCheckBox("Outside FOV Cueing")        
        self.cueing_outside_fov_checkbox.clicked.connect(self.gui_state_changed)
        self.cueing_outside_fov_checkbox.setChecked(False)
        # blink rate fov
        blink_rate_label = QLabel("Blink (Hz)")
        self.blink_rate_dspinbox = QDoubleSpinBox()
        self.blink_rate_dspinbox.setKeyboardTracking(False)
        self.blink_rate_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.blink_rate_dspinbox.setRange(0.1, 5.)
        self.blink_rate_dspinbox.setSingleStep(0.1)
        self.blink_rate_dspinbox.setValue(1.0)
        # size fov
        size_label = QLabel("Size")
        self.cue_fov_size_spinbox = QSpinBox()
        self.cue_fov_size_spinbox.setKeyboardTracking(False)
        self.cue_fov_size_spinbox.valueChanged.connect(self.gui_state_changed)
        self.cue_fov_size_spinbox.setMaximum(5.)
        self.cue_fov_size_spinbox.setMinimum(1.)
        self.cue_fov_size_spinbox.setSingleStep(1.)
        self.cue_fov_size_spinbox.setValue(1.)
        # goal reached visual cue
        self.cueing_goal_reached_checkbox = QCheckBox("Goal Reached Cueing")        
        self.cueing_goal_reached_checkbox.clicked.connect(self.gui_state_changed)
        self.cueing_goal_reached_checkbox.setChecked(False)

        # layout
        vision_layout = QGridLayout()
        vision_layout.addWidget(self.vision_enable_checkbox,        0, 0, 1, 1)
        vision_layout.addWidget(self.vision_remove_ground_checkbox, 0, 1, 1, 1)
        vision_layout.addWidget(min_depth_label,                    0, 2, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.min_depth_dspinbox,            0, 3, 1, 1)
        vision_layout.addWidget(foreground_min_intensity_label,         0, 4, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.foreground_min_intensity_spinbox,  0, 5, 1, 1)
        vision_layout.addWidget(vision_mode_label,                  1, 0, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.vision_mode_combo,             1, 1, 1, 1)
        vision_layout.addWidget(max_depth_label,                    1, 2, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.max_depth_dspinbox,            1, 3, 1, 1)
        vision_layout.addWidget(foreground_max_intensity_label,         1, 4, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.foreground_max_intensity_spinbox,  1, 5, 1, 1)
        vision_layout.addWidget(background_intensity_label,         2, 4, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.background_intensity_spinbox,  2, 5, 1, 1)
        vision_layout.addWidget(self.cueing_outside_fov_checkbox,   3, 0, 1, 1)
        vision_layout.addWidget(blink_rate_label,                   3, 2, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.blink_rate_dspinbox,           3, 3, 1, 1)
        vision_layout.addWidget(size_label,                         3, 4, 1, 1, Qt.AlignRight)
        vision_layout.addWidget(self.cue_fov_size_spinbox,          3, 5, 1, 1)
        vision_layout.addWidget(self.cueing_goal_reached_checkbox,  4, 0, 1, 1)

        vision_group = QGroupBox("Vision Feedback")
        vision_group.setLayout(vision_layout)

        # haptic feedback
        # enable
        self.haptic_enable_checkbox = QCheckBox("Haptic Enable")
        self.haptic_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.haptic_enable_checkbox.setChecked(True)
        # mode
        self.haptic_modes = [            
            'Path',
            'Landmark',
        ]
        haptic_mode_label = QLabel("Mode")
        self.haptic_mode_combo = QComboBox()
        self.haptic_mode_combo.insertItems(0, self.haptic_modes)
        self.haptic_mode_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.haptic_mode_combo.setCurrentIndex(0)
        # invert-y
        self.haptic_invert_y_checkbox = QCheckBox("Invert Y")
        self.haptic_invert_y_checkbox.clicked.connect(self.gui_state_changed)
        self.haptic_invert_y_checkbox.setChecked(False)
        # pulse rate
        pulse_rate_label = QLabel("Rate (Hz)")
        self.pulse_rate_qspinbox = QDoubleSpinBox()
        self.pulse_rate_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.pulse_rate_qspinbox.setRange(0., 10.)
        self.pulse_rate_qspinbox.setSingleStep(0.1)
        self.pulse_rate_qspinbox.setValue(6.)
        # layout
        haptic_layout = QGridLayout()
        haptic_layout.addWidget(self.haptic_enable_checkbox,    0, 0, 1, 1)
        haptic_layout.addWidget(self.haptic_invert_y_checkbox,  0, 1, 1, 1)        
        haptic_layout.addWidget(haptic_mode_label,              0, 2, 1, 1, Qt.AlignRight)
        haptic_layout.addWidget(self.haptic_mode_combo,         0, 3, 1, 1)
        haptic_layout.addWidget(pulse_rate_label,               0, 4, 1, 1, Qt.AlignRight)
        haptic_layout.addWidget(self.pulse_rate_qspinbox,       0, 5, 1, 1)
        haptic_group = QGroupBox("Haptic Feedback")
        haptic_group.setLayout(haptic_layout)

        # audio settings
        # enable
        self.audio_enable_checkbox = QCheckBox("Audio Enable")
        self.audio_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.audio_enable_checkbox.setChecked(True)
        # mode
        self.audio_modes = [            
            'Obstacle',
            'Landmark',
        ]
        audio_mode_label = QLabel("Mode")
        self.audio_mode_combo = QComboBox()
        self.audio_mode_combo.insertItems(0, self.audio_modes)
        self.audio_mode_combo.currentIndexChanged.connect(self.gui_state_changed)    
        self.audio_mode_combo.setCurrentIndex(0)
        # # distance threshold
        # audio_distance_threshold_label = QLabel("Max Distance (m)")
        # self.audio_distance_threshold_qspinbox = QDoubleSpinBox()
        # self.audio_distance_threshold_qspinbox.valueChanged.connect(self.gui_state_changed)
        # self.audio_distance_threshold_qspinbox.setRange(0., 30.)
        # self.audio_distance_threshold_qspinbox.setSingleStep(1.)
        # self.audio_distance_threshold_qspinbox.setValue(1.)        
        # speech period
        audio_update_rate_label = QLabel("Rate (Hz)")
        self.audio_update_rate_qspinbox = QDoubleSpinBox()
        self.audio_update_rate_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.audio_update_rate_qspinbox.setRange(0., 10.)
        self.audio_update_rate_qspinbox.setSingleStep(1.)
        self.audio_update_rate_qspinbox.setValue(1.)


        # Obstacle Avoidance:

        # Enable Audio Obstacle Avoidance
        self.enable_audio_obstacle_announcement_checkbox = QCheckBox("Enable Obstacle Avoidance")
        self.enable_audio_obstacle_announcement_checkbox.clicked.connect(self.gui_state_changed)
        self.enable_audio_obstacle_announcement_checkbox.setChecked(True)
        # Closest Obstacle Control
        self.announce_closest_obstacle_checkbox = QCheckBox("Announce Only Closest Obstacle")
        self.announce_closest_obstacle_checkbox.clicked.connect(self.gui_state_changed)
        self.announce_closest_obstacle_checkbox.setChecked(True)
        # Limit Closest Obstacle to Announcement Range
        self.limit_closest_obstacle_range_checkbox = QCheckBox("Limit Closest Obstacle Search to Announcement Angle")
        self.limit_closest_obstacle_range_checkbox.clicked.connect(self.gui_state_changed)
        self.limit_closest_obstacle_range_checkbox.setChecked(False)
        # Announcement Angle Range (deg)
        announcement_angle_range_label = QLabel("Announcement Angle (+/- deg)")
        self.announcement_range_qspinbox = QDoubleSpinBox()
        self.announcement_range_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.announcement_range_qspinbox.setRange(0., 180.)
        self.announcement_range_qspinbox.setSingleStep(1.)
        self.announcement_range_qspinbox.setValue(45.)
        # Announce Distance Near (ft)
        announcement_distance_near_label = QLabel("Near Announce Distance (ft)")
        self.announcement_distance_near_qspinbox = QDoubleSpinBox()
        self.announcement_distance_near_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.announcement_distance_near_qspinbox.setRange(0., 6.)
        self.announcement_distance_near_qspinbox.setSingleStep(1.)
        self.announcement_distance_near_qspinbox.setValue(2.)
        # Announce Distance Far (ft)
        announcement_distance_far_label = QLabel("Far Announce Distance (ft)")
        self.announcement_distance_far_qspinbox = QDoubleSpinBox()
        self.announcement_distance_far_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.announcement_distance_far_qspinbox.setRange(0., 20.)
        self.announcement_distance_far_qspinbox.setSingleStep(1.)
        self.announcement_distance_far_qspinbox.setValue(6.)
        # Clear Distance Near (ft)
        clear_distance_near_label = QLabel("Near Clear Distance (ft)")
        self.clear_distance_near_qspinbox = QDoubleSpinBox()
        self.clear_distance_near_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.clear_distance_near_qspinbox.setRange(0., 10.)
        self.clear_distance_near_qspinbox.setSingleStep(1.)
        self.clear_distance_near_qspinbox.setValue(6.)
        # Clear Distance Far (ft)
        clear_distance_far_label = QLabel("Far Clear Distance (ft)")
        self.clear_distance_far_qspinbox = QDoubleSpinBox()
        self.clear_distance_far_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.clear_distance_far_qspinbox.setRange(0., 30.)
        self.clear_distance_far_qspinbox.setSingleStep(1.)
        self.clear_distance_far_qspinbox.setValue(10.)
        # Clearance Angle (deg)
        clearance_angle_label = QLabel("Clearance Angle Between Announcements (deg)")
        self.clearance_angle_qspinbox = QDoubleSpinBox()
        self.clearance_angle_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.clearance_angle_qspinbox.setRange(0., 90.)
        self.clearance_angle_qspinbox.setSingleStep(1.)
        self.clearance_angle_qspinbox.setValue(30.)
        # Clearance Distance Near (ft)
        clearance_distance_near_label = QLabel("Clearance Between Near Announcments (ft)")
        self.clearance_distance_near_qspinbox = QDoubleSpinBox()
        self.clearance_distance_near_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.clearance_distance_near_qspinbox.setRange(0., 6.)
        self.clearance_distance_near_qspinbox.setSingleStep(1.)
        self.clearance_distance_near_qspinbox.setValue(2.)
        # Clearance Distance Far (ft)
        clearance_distance_far_label = QLabel("Clearance Between Far Announcments (ft)")
        self.clearance_distance_far_qspinbox = QDoubleSpinBox()
        self.clearance_distance_far_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.clearance_distance_far_qspinbox.setRange(0., 10.)
        self.clearance_distance_far_qspinbox.setSingleStep(1.)
        self.clearance_distance_far_qspinbox.setValue(3.)


        # audio obstacle layout
        audio_obstacle_layout = QGridLayout()
        audio_obstacle_layout.addWidget(self.enable_audio_obstacle_announcement_checkbox, 0, 0, 1, 2)
        audio_obstacle_layout.addWidget(self.announce_closest_obstacle_checkbox,    1, 0, 1, 2)
        audio_obstacle_layout.addWidget(self.limit_closest_obstacle_range_checkbox, 2, 0, 1, 2)

        audio_obstacle_layout.addWidget(announcement_angle_range_label,     3, 0, 1, 1)
        audio_obstacle_layout.addWidget(self.announcement_range_qspinbox,   3, 1, 1, 1)
        audio_obstacle_layout.addWidget(announcement_distance_near_label,   4, 0, 1, 1)
        audio_obstacle_layout.addWidget(self.announcement_distance_near_qspinbox, 4, 1, 1, 1)
        audio_obstacle_layout.addWidget(announcement_distance_far_label,    5, 0, 1, 1)
        audio_obstacle_layout.addWidget(self.announcement_distance_far_qspinbox, 5, 1, 1, 1)
        audio_obstacle_layout.addWidget(clear_distance_near_label,          6, 0, 1, 1)
        audio_obstacle_layout.addWidget(self.clear_distance_near_qspinbox,  6, 1, 1, 1)
        audio_obstacle_layout.addWidget(clear_distance_far_label,           7, 0, 1, 1)
        audio_obstacle_layout.addWidget(self.clear_distance_far_qspinbox,   7, 1, 1, 1)
        audio_obstacle_layout.addWidget(clearance_angle_label,              3, 2, 1, 1)
        audio_obstacle_layout.addWidget(self.clearance_angle_qspinbox,      3, 3, 1, 1)
        audio_obstacle_layout.addWidget(clearance_distance_near_label,      4, 2, 1, 1)
        audio_obstacle_layout.addWidget(self.clearance_distance_near_qspinbox, 4, 3, 1, 1)
        audio_obstacle_layout.addWidget(clearance_distance_far_label,       5, 2, 1, 1)
        audio_obstacle_layout.addWidget(self.clearance_distance_far_qspinbox, 5, 3, 1, 1)

        # obstacle avoidance group
        audio_obstacle_group = QGroupBox("Obstacle Avoidance")
        audio_obstacle_group.setLayout(audio_obstacle_layout)
        
        # layout
        audio_layout = QGridLayout()
        audio_layout.addWidget(self.audio_enable_checkbox,  0, 0, 1, 1)
        audio_layout.addWidget(audio_mode_label,            0, 1, 1, 1, Qt.AlignRight)
        audio_layout.addWidget(self.audio_mode_combo,       0, 2, 1, 1)
        audio_layout.addWidget(audio_update_rate_label,         0, 3, 1, 1, Qt.AlignRight)
        audio_layout.addWidget(self.audio_update_rate_qspinbox, 0, 4, 1, 1)
        #audio_layout.addWidget(audio_distance_threshold_label, 1, 0, 1, 2, Qt.AlignRight)
        #audio_layout.addWidget(self.audio_distance_threshold_qspinbox, 1, 2, 1, 1)
        audio_layout.addWidget(audio_obstacle_group,        1, 0, 1, 5)

        audio_group = QGroupBox("Audio Feedback")
        audio_group.setLayout(audio_layout)
        
        # Performance Feedback
        # 
        # start recording button
        self.start_perf_recording_button = QPushButton("Start Recording")
        self.start_perf_recording_button.clicked.connect(self.start_recording_clicked_callback)
        # stop recording button
        self.stop_perf_recording_button = QPushButton("Stop Recording")
        self.stop_perf_recording_button.clicked.connect(self.stop_recording_clicked_callback)
        self.set_performance_recording(False)

        # layout
        performance_layout = QGridLayout()
        performance_layout.addWidget(self.start_perf_recording_button,   0, 0, 1, 1)
        performance_layout.addWidget(self.stop_perf_recording_button,    0, 1, 1, 1)

        performance_group = QGroupBox("Performance Feedback")
        performance_group.setLayout(performance_layout)

        # widget layout
        widget_layout = QVBoxLayout()
        widget_layout.addWidget(vision_group)
        widget_layout.addWidget(haptic_group)
        widget_layout.addWidget(audio_group)
        widget_layout.addWidget(performance_group)
        self.setLayout(widget_layout)

        self.widget_initialized = True


    def get_state(self, settings: GUISettingsRequest):
        """
        Copy state information from this widget to corresponding fields of the 
        settings argument
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        # vision
        # enable
        if self.vision_enable_checkbox.isChecked():
            settings.vision_enable = True
        else:
            settings.vision_enable = False
        # remove ground
        if self.vision_remove_ground_checkbox.isChecked():
            settings.vision_remove_ground = True
        else:
            settings.vision_remove_ground = False
        # mode
        if self.vision_mode_combo.currentText() == "Argus":
            settings.vision_mode = "Argus"
        elif self.vision_mode_combo.currentText() == "Obstacle":
            settings.vision_mode = "Obstacle"
        elif self.vision_mode_combo.currentText() == "Depth":
            settings.vision_mode = "Depth"            
        elif self.vision_mode_combo.currentText() == "Passthrough":
            settings.vision_mode = "Passthrough"
        elif self.vision_mode_combo.currentText() == "None":
            settings.vision_mode = "None"
        else: assert(False)
        settings.vision_foreground_min_intensity = self.foreground_min_intensity_spinbox.value()
        settings.vision_foreground_max_intensity = self.foreground_max_intensity_spinbox.value()
        settings.vision_background_intensity = self.background_intensity_spinbox.value()
        settings.vision_min_depth = self.min_depth_dspinbox.value()
        settings.vision_max_depth = self.max_depth_dspinbox.value()

        # cueing outside fov 
        if self.cueing_outside_fov_checkbox.isChecked():
            if settings.goal_type == 'Waypoint':
                settings.goal_cueing_outside_fov = True
                settings.landmark_cueing_outside_fov = False
            elif settings.goal_type == 'Landmark':
                settings.goal_cueing_outside_fov = False
                settings.landmark_cueing_outside_fov = True
        else:
            settings.goal_cueing_outside_fov = False
            settings.landmark_cueing_outside_fov = False

        # cueing blink rate
        settings.visual_cueing_blink_rate = self.blink_rate_dspinbox.value()
        # cueing cueing size
        settings.visual_cueing_size = self.cue_fov_size_spinbox.value()
        # goad reached visual cueing
        if self.cueing_goal_reached_checkbox.isChecked():
            settings.visual_goal_reached_cueing = True
        else:
            settings.visual_goal_reached_cueing = False

        # haptic
        # enable
        if self.haptic_enable_checkbox.isChecked():
            settings.haptic_enable = True
        else:
            settings.haptic_enable = False
        # mode
        if self.haptic_mode_combo.currentText() == "Path":
            settings.haptic_mode = "Path"
        elif self.haptic_mode_combo.currentText() == "Landmark":
            settings.haptic_mode = "Landmark"     
        else: assert(False)
        # pulse rate
        settings.haptic_pulse_rate = self.pulse_rate_qspinbox.value()
        # inverted-y
        if self.haptic_invert_y_checkbox.isChecked():
            settings.haptic_invert_y = True
        else:
            settings.haptic_invert_y = False

        # audio
        # enable
        if self.audio_enable_checkbox.isChecked():
            settings.audio_enable = True
        else:
            settings.audio_enable = False
        # mode
        if self.audio_mode_combo.currentText() == "Obstacle":
            settings.audio_mode = "Obstacle"
        elif self.audio_mode_combo.currentText() == "Landmark":
            settings.audio_mode = "Landmark"     
        else: assert(False)
        #settings.audio_distance_threshold = self.audio_distance_threshold_qspinbox.value()
        settings.audio_update_rate = self.audio_update_rate_qspinbox.value()

        # audio obstacle settings
        # announce obstacle enable
        if self.enable_audio_obstacle_announcement_checkbox.isChecked():
            settings.audio_obstacle_announce_enable = True
        else:
            settings.audio_obstacle_announce_enable = False
        # announce only closest obstacle
        if self.announce_closest_obstacle_checkbox.isChecked():
            settings.audio_obstacle_announce_only_closest = True
        else:
            settings.audio_obstacle_announce_only_closest = False
        # limit closest obstacle to announcement range
        if self.limit_closest_obstacle_range_checkbox.isChecked():
            settings.audio_obstacle_limit_closest_to_announcement_range = True
        else:
            settings.audio_obstacle_limit_closest_to_announcement_range = False
        # numeric settings
        settings.audio_obstacle_announce_range_from_center_deg = self.announcement_range_qspinbox.value()
        settings.audio_obstacle_announce_distance_near_ft = self.announcement_distance_near_qspinbox.value()
        settings.audio_obstacle_announce_distance_far_ft = self.announcement_distance_far_qspinbox.value()
        settings.audio_obstacle_clear_distance_near_ft = self.clear_distance_near_qspinbox.value()
        settings.audio_obstacle_clear_distance_far_ft = self.clear_distance_far_qspinbox.value()
        settings.audio_obstacle_clearance_angle_deg = self.clearance_angle_qspinbox.value()
        settings.audio_obstacle_clearance_distance_near_ft = self.clearance_distance_near_qspinbox.value()
        settings.audio_obstacle_clearance_distance_far_ft = self.clearance_distance_far_qspinbox.value()

        # performance
        settings.performance_rosbag_recording = self.is_perfornance_recording()

        return settings


    def set_state(self, settings: GUISettingsRequest):
        """
        Set widget values to the argument settings; for this function return a boolean
        for whether the state changed or not (rather than calling the state changed function
        used for changes from GUI callbacks) so that the state changed function isn't called
        several times by different widgets for the same set of changes in case the settings
        argument includes changes for multiple different widgets all at once.

        Returns
            True:   a setting was changed
            False:  no setting changed (current settings already match the requested settings)
        """

        # propagate to widget children
        state_change = WidgetBase.set_state(self, settings)
        
        # vision
        # enable
        if settings.vision_enable and not self.vision_enable_checkbox.isChecked():
            self.vision_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.vision_enable and self.vision_enable_checkbox.isChecked():
            self.vision_enable_checkbox.setChecked(False)
            state_change = True
        # remove ground
        if settings.vision_remove_ground and not self.vision_remove_ground_checkbox.isChecked():
            self.vision_remove_ground_checkbox.setChecked(True)
            state_change = True
        elif not settings.vision_remove_ground and self.vision_remove_ground_checkbox.isChecked():
            self.vision_remove_ground_checkbox.setChecked(False)
            state_change = True
        # mode
        if settings.vision_mode == "Argus" and self.vision_mode_combo.currentText() != "Argus":
            self.vision_mode_combo.setCurrentText("Argus")
            state_change = True        
        elif settings.vision_mode == "Obstacle" and self.vision_mode_combo.currentText() != "Obstacle":
            self.vision_mode_combo.setCurrentText("Obstacle")
            state_change = True
        elif settings.vision_mode == "Depth" and self.vision_mode_combo.currentText() != "Depth":
            self.vision_mode_combo.setCurrentText("Depth")
            state_change = True
        elif settings.vision_mode == "Passthrough" and self.vision_mode_combo.currentText() != "Passthrough":
            self.vision_mode_combo.setCurrentText("Passthrough")
            state_change = True
        elif settings.vision_mode == "None" and self.vision_mode_combo.currentText() != "None":
            self.vision_mode_combo.setCurrentText("None")
            state_change = True
        # foreground max intensity
        if settings.vision_foreground_max_intensity != self.foreground_max_intensity_spinbox.value():
            self.foreground_max_intensity_spinbox.setValue(settings.vision_foreground_max_intensity)
            state_change = True
        # foreground min intensity
        if settings.vision_foreground_min_intensity != self.foreground_min_intensity_spinbox.value():
            self.foreground_min_intensity_spinbox.setValue(settings.vision_foreground_min_intensity)
            state_change = True
        # background intensity
        if settings.vision_background_intensity != self.background_intensity_spinbox.value():
            self.background_intensity_spinbox.setValue(settings.vision_background_intensity)
            state_change = True
        # max depth
        if settings.vision_max_depth != self.max_depth_dspinbox.value():
            self.max_depth_dspinbox.setValue(settings.vision_max_depth)
            state_change = True
        # min depth
        if settings.vision_min_depth != self.min_depth_dspinbox.value():
            self.min_depth_dspinbox.setValue(settings.vision_min_depth)
            state_change = True
        # cueing outside fov 
        if settings.goal_type == 'Waypoint':
            if settings.goal_cueing_outside_fov != self.cueing_outside_fov_checkbox.isChecked():
                self.cueing_outside_fov_checkbox.setChecked(settings.goal_cueing_outside_fov)
        elif settings.goal_type == 'Landmark':
            if settings.landmark_cueing_outside_fov != self.cueing_outside_fov_checkbox.isChecked():
                self.cueing_outside_fov_checkbox.setChecked(settings.landmark_cueing_outside_fov)

        # cueing blink rate
        if settings.visual_cueing_blink_rate != self.blink_rate_dspinbox.value():
            self.blink_rate_dspinbox.setValue(settings.visual_cueing_blink_rate)
        # visual cueing outse fov size
        if settings.visual_cueing_size != self.cue_fov_size_spinbox.value():
            self.cue_fov_size_spinbox.setValue(settings.visual_cueing_size)

        # goal reached visual cue
        if settings.visual_goal_reached_cueing != self.cueing_goal_reached_checkbox.isChecked():
            self.cueing_goal_reached_checkbox.setChecked(settings.visual_goal_reached_cueing)
        

        # haptic
        # enable
        if settings.haptic_enable and not self.haptic_enable_checkbox.isChecked():
            self.haptic_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.haptic_enable and self.haptic_enable_checkbox.isChecked():
            self.haptic_enable_checkbox.setChecked(False)
            state_change = True
        # mode
        if settings.haptic_mode == "Path" and self.haptic_mode_combo.currentText() != "Path":
            self.haptic_mode_combo.setCurrentText("Path")
            state_change = True        
        elif settings.haptic_mode == "Landmark" and self.haptic_mode_combo.currentText() != "Landmark":
            self.haptic_mode_combo.setCurrentText("Landmark")
            state_change = True
        # pulse rate
        if settings.haptic_pulse_rate != self.pulse_rate_qspinbox.value():
            self.pulse_rate_qspinbox.setValue(settings.haptic_pulse_rate)
            state_change = True
        # invert-y
        if settings.haptic_invert_y and not self.haptic_invert_y_checkbox.isChecked():
            self.haptic_invert_y_checkbox.setChecked(True)
            state_change = True
        elif not settings.haptic_invert_y and self.haptic_invert_y_checkbox.isChecked():
            self.haptic_invert_y_checkbox.setChecked(False)
            state_change = True

        # audio
        # enable
        if settings.audio_enable and not self.audio_enable_checkbox.isChecked():
            self.audio_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.audio_enable and self.audio_enable_checkbox.isChecked():
            self.audio_enable_checkbox.setChecked(False)
            state_change = True
        # mode
        if settings.audio_mode == "Obstacle" and self.audio_mode_combo.currentText() != "Obstacle":
            self.audio_mode_combo.setCurrentText("Obstacle")
            state_change = True        
        elif settings.audio_mode == "Landmark" and self.audio_mode_combo.currentText() != "Landmark":
            self.audio_mode_combo.setCurrentText("Landmark")
            state_change = True
        # # distance threshold
        # if settings.audio_distance_threshold != self.audio_distance_threshold_qspinbox.value():
        #     self.audio_distance_threshold_qspinbox.setValue(settings.audio_distance_threshold)
        #     state_change = True
        # speech period
        if settings.audio_update_rate != self.audio_update_rate_qspinbox.value():
            self.audio_update_rate_qspinbox.setValue(settings.audio_update_rate)
            state_change = True

        # audio obstacle settings
        # announce obstacle enable
        if settings.audio_obstacle_announce_enable and not self.enable_audio_obstacle_announcement_checkbox.isChecked():
            self.enable_audio_obstacle_announcement_checkbox.setChecked(True)
            state_change = True
        elif not settings.audio_obstacle_announce_enable and self.enable_audio_obstacle_announcement_checkbox.isChecked():
            self.enable_audio_obstacle_announcement_checkbox.setChecked(False)
            state_change = True
        # announce only closest obstacle
        if settings.audio_obstacle_announce_only_closest and not self.announce_closest_obstacle_checkbox.isChecked():
            self.announce_closest_obstacle_checkbox.setChecked(True)
            state_change = True
        elif not settings.audio_obstacle_announce_only_closest and self.announce_closest_obstacle_checkbox.isChecked():
            self.announce_closest_obstacle_checkbox.setChecked(False)
            state_change = True
        # limit closest obstacle to announcement range
        if settings.audio_obstacle_limit_closest_to_announcement_range and not self.limit_closest_obstacle_range_checkbox.isChecked():
            self.limit_closest_obstacle_range_checkbox.setChecked(True)
            state_change = True
        elif not settings.audio_obstacle_limit_closest_to_announcement_range and self.limit_closest_obstacle_range_checkbox.isChecked():
            self.limit_closest_obstacle_range_checkbox.setChecked(False)
            state_change = True
        # numeric settings
        if settings.audio_obstacle_announce_range_from_center_deg != self.announcement_range_qspinbox.value():
            self.announcement_range_qspinbox.setValue(settings.audio_obstacle_announce_range_from_center_deg)
            state_change = True
        if settings.audio_obstacle_announce_distance_near_ft != self.announcement_distance_near_qspinbox.value():
            self.announcement_distance_near_qspinbox.setValue(settings.audio_obstacle_announce_distance_near_ft)
            state_change = True
        if settings.audio_obstacle_announce_distance_far_ft != self.announcement_distance_far_qspinbox.value():
            self.announcement_distance_far_qspinbox.setValue(settings.audio_obstacle_announce_distance_far_ft)
            state_change = True
        if settings.audio_obstacle_clear_distance_near_ft != self.clear_distance_near_qspinbox.value():
            self.clear_distance_near_qspinbox.setValue(settings.audio_obstacle_clear_distance_near_ft)
            state_change = True
        if settings.audio_obstacle_clear_distance_far_ft != self.clear_distance_far_qspinbox.value():
            self.clear_distance_far_qspinbox.setValue(settings.audio_obstacle_clear_distance_far_ft)
            state_change = True
        if settings.audio_obstacle_clearance_angle_deg != self.clearance_angle_qspinbox.value():
            self.clearance_angle_qspinbox.setValue(settings.audio_obstacle_clearance_angle_deg)
            state_change = True
        if settings.audio_obstacle_clearance_distance_near_ft != self.clearance_distance_near_qspinbox.value():
            self.clearance_distance_near_qspinbox.setValue(settings.audio_obstacle_clearance_distance_near_ft)
            state_change = True
        if settings.audio_obstacle_clearance_distance_far_ft != self.clearance_distance_far_qspinbox.value():
            self.clearance_distance_far_qspinbox.setValue(settings.audio_obstacle_clearance_distance_far_ft)
            state_change = True

        # perfomance
        #
        if settings.performance_rosbag_recording != self.is_perfornance_recording():
            self.set_performance_recording(settings.performance_rosbag_recording)
            state_change = True

        return state_change


    ### GUI Callbacks
    def start_recording_clicked_callback(self):
        
        self.set_performance_recording(True)
        if self.widget_initialized:
            self.state_changed()
        
    def stop_recording_clicked_callback(self):
        
        self.set_performance_recording(False)
        if self.widget_initialized:
            self.state_changed()


    ### Other Methods

    def set_performance_recording(self, enable_recording):
        
        if enable_recording:
            self.start_perf_recording_button.setEnabled(False)
            self.stop_perf_recording_button.setEnabled(True)
            self.start_perf_recording_button.setStyleSheet("")
            self.stop_perf_recording_button.setStyleSheet("background-color : #bc5148")
        else:
            self.start_perf_recording_button.setEnabled(True)
            self.stop_perf_recording_button.setEnabled(False)
            self.start_perf_recording_button.setStyleSheet("background-color : #85c88a")
            self.stop_perf_recording_button.setStyleSheet("")


    def is_perfornance_recording(self):

        if self.start_perf_recording_button.isEnabled():
            return False
        else:
            return True

    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()
