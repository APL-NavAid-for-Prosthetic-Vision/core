# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

#List of possible settings:
#odom update rate
#enable/disable haptics
#enable/disable argus
#enable/disable audio
#haptics update rate
#haptics vert/horiz fov
#argus vert/horiz fov

#feedback update rate
#userfeedback/visual size (1x1 2x2 3x3)
#userfeedback/visual background gray level
#userfeedback/visual brightness
#userfeedback/visual 


class ExperimentSettingsGroup(QGroupBox):
    def __init__(self, tab):
        super().__init__("Experiment Settings")

        self.settings_tab = tab
        experiment_settings_layout = QGridLayout()
        
        #haptics settings
        haptics_group = QGroupBox("Haptics")
        haptics_layout = QGridLayout()
        
        haptics_enable_group = QGroupBox()
        haptics_enable_group_layout = QGridLayout()
        enable_haptics_label = QLabel("Haptics: ")
        self.enable_haptics_radio = QRadioButton("Enable")
        self.enable_haptics_radio.setChecked(True)
        self.disable_haptics_radio = QRadioButton("Disable")
        haptics_enable_group_layout.addWidget(enable_haptics_label, 0, 0, 1, 1)
        haptics_enable_group_layout.addWidget(self.enable_haptics_radio, 0, 1, 1, 1)
        haptics_enable_group_layout.addWidget(self.disable_haptics_radio, 0, 2, 1, 1)
        haptics_enable_group.setLayout(haptics_enable_group_layout)

        haptics_update_label = QLabel("Update Rate:")
        self.haptics_update_line_edit = QLineEdit("6")

        haptics_invert_y_label = QLabel("Invert Y:")
        self.haptics_invert_y_enable_radio = QRadioButton("Enable")
        self.haptics_invert_y_disable_radio = QRadioButton("Disable")
        self.haptics_invert_y_disable_radio.setChecked(True)

        

        # haptics_layout.addWidget(enable_haptics_label, 0, 0, 1, 1)
        # haptics_layout.addWidget(self.enable_haptics_radio, 0, 1, 1, 1)
        # haptics_layout.addWidget(self.disable_haptics_radio, 0, 2, 1, 1)
        haptics_layout.addWidget(haptics_invert_y_label, 1, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_invert_y_enable_radio, 1, 1, 1, 1)
        haptics_layout.addWidget(self.haptics_invert_y_disable_radio, 1, 2, 1, 1)
        haptics_layout.addWidget(haptics_enable_group, 0, 0, 1, 3)
        haptics_layout.addWidget(haptics_update_label, 2, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_update_line_edit, 2, 1, 1, 2)
        
        
        haptics_group.setLayout(haptics_layout)

        #argus settings
        argus_group = QGroupBox("Visual")
        argus_layout = QGridLayout()

        enable_argus_label = QLabel("Visual: ")
        self.enable_visual_radio = QRadioButton("Enable")
        self.enable_visual_radio.setChecked(True)
        self.disable_visual_radio = QRadioButton("Disable")

        argus_horiz_fov_label = QLabel("Horizontal fov")
        self.visual_horiz_fov_line_edit = QLineEdit("20")

        argus_vert_fov_label = QLabel("Vertical fov")
        self.visual_vert_fov_line_edit = QLineEdit("12")

        argus_layout.addWidget(enable_argus_label, 0, 0, 1, 1)
        argus_layout.addWidget(self.enable_visual_radio, 0, 1, 1, 1)
        argus_layout.addWidget(self.disable_visual_radio, 0, 2, 1, 1)
        argus_layout.addWidget(argus_horiz_fov_label, 2, 0, 1, 1)
        argus_layout.addWidget(self.visual_horiz_fov_line_edit, 2, 1, 1, 2)
        argus_layout.addWidget(argus_vert_fov_label, 3, 0, 1, 1)
        argus_layout.addWidget(self.visual_vert_fov_line_edit, 3, 1, 1, 2)
        argus_group.setLayout(argus_layout)


        #audio settings
        audio_group = QGroupBox("Audio")
        audio_layout = QGridLayout()

        enable_audio_label = QLabel("Audio: ")
        self.enable_audio_radio = QRadioButton("Enable")
        self.enable_audio_radio.setChecked(True)
        self.disable_audio_radio = QRadioButton("Disable")
        self.list_landmarks_button = QPushButton("List Landmarks")
        self.list_landmarks_button.clicked.connect(self.settings_tab.gui_window.gui_node.list_landmarks)
        distance_threshold_label = QLabel("Distance Threshold: ")
        self.distance_threshold_line_edit = QLineEdit("1")
        speech_period_label = QLabel("Speech Period:")
        self.speech_period_line_edit = QLineEdit("1")


        audio_layout.addWidget(enable_audio_label, 0, 0, 1, 1)
        audio_layout.addWidget(self.enable_audio_radio, 0, 1, 1, 1)
        audio_layout.addWidget(self.disable_audio_radio, 0, 2, 1, 1)
        audio_layout.addWidget(self.list_landmarks_button, 1, 0, 1, 3)
        audio_layout.addWidget(distance_threshold_label, 2, 0, 1, 1)
        audio_layout.addWidget(self.distance_threshold_line_edit, 2, 1, 1, 2)
        audio_layout.addWidget(speech_period_label, 3, 0, 1, 1)
        audio_layout.addWidget(self.speech_period_line_edit, 3, 1, 1, 2)
        audio_group.setLayout(audio_layout)

        experiment_settings_layout.addWidget(haptics_group, 0, 0, 1, 1)
        experiment_settings_layout.addWidget(argus_group, 1, 0, 1, 1)
        experiment_settings_layout.addWidget(audio_group, 2, 0, 1, 1)
        self.setLayout(experiment_settings_layout)
    
    #update settings from response from service call
    def handle_update_settings(self):
        
        if self.settings_tab.enable_haptic_feedback == True:
            self.enable_haptics_radio.setChecked(True)
            self.disable_haptics_radio.setChecked(False)
        else:
            self.enable_haptics_radio.setChecked(False)
            self.disable_haptics_radio.setChecked(True)

        if self.settings_tab.enable_visual_feedback == True:
            self.enable_visual_radio.setChecked(True)
            self.disable_visual_radio.setChecked(False)
        else:
            self.enable_visual_radio.setChecked(False)
            self.disable_visual_radio.setChecked(True)
        
        if self.settings_tab.enable_audio_feedback == True:
            self.enable_audio_radio.setChecked(True)
            self.disable_audio_radio.setChecked(False)
        else:
            self.enable_audio_radio.setChecked(False)
            self.disable_audio_radio.setChecked(True)
        
        self.haptics_update_line_edit.setText(str(self.settings_tab.haptic_update_rate))
        self.visual_horiz_fov_line_edit.setText(str(self.settings_tab.visual_horiz_fov))
        self.visual_vert_fov_line_edit.setText(str(self.settings_tab.visual_vert_fov))
        self.distance_threshold_line_edit.setText(str(self.settings_tab.landmark_dist_thresh))
        self.speech_period_line_edit.setText(str(self.settings_tab.speech_period))        

        if self.settings_tab.haptics_invert_y == True:
            self.haptics_invert_y_enable_radio.setChecked(True)
            self.haptics_invert_y_disable_radio.setChecked(False)
        else:
            self.haptics_invert_y_enable_radio.setChecked(False)
            self.haptics_invert_y_disable_radio.setChecked(True)
