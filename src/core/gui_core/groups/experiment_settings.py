# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

#List of possible settings:
#odom update rate
#enable/disable haptics
#enable/disable visual
#enable/disable audio
#haptics update rate
#haptics vert/horiz fov

#feedback update rate
#userfeedback/visual size (1x1 2x2 3x3)
#userfeedback/visual background gray level
#userfeedback/visual brightness
#userfeedback/visual 


class ExperimentSettingsGroup(QGroupBox):
    def __init__(self, parent):
        super().__init__("Experiment Settings")
        
        self.widget_parent = parent
        self.settings_tab = parent

        # visual settings
        # visual enable        
        enable_visual_label = QLabel("Visual: ")
        self.enable_visual_radio = QRadioButton("Enable")
        self.enable_visual_radio.setChecked(True)
        self.disable_visual_radio = QRadioButton("Disable")
        enable_visual_radio_layout = QHBoxLayout()
        enable_visual_radio_layout.addWidget(enable_visual_label)
        enable_visual_radio_layout.addWidget(self.enable_visual_radio)
        enable_visual_radio_layout.addWidget(self.disable_visual_radio)
        enable_visual_radio_group = QGroupBox()
        enable_visual_radio_group.setLayout(enable_visual_radio_layout)
        # visual mode
        visual_mode_group = QGroupBox()
        visual_mode_group_layout = QGridLayout()
        self.visual_mode_label = QLabel("Visual Mode: ")
        self.visual_mode_landmark_radio = QRadioButton("Landmark")
        self.visual_mode_landmark_radio.setChecked(True)
        self.visual_mode_landmark_radio.toggled.connect(self.haptics_landmark_toggled)
        self.visual_mode_path_radio = QRadioButton("Path")
        self.visual_mode_path_radio.toggled.connect(self.haptics_path_toggled)
        visual_mode_group_layout.addWidget(self.visual_mode_label, 0, 0, 1, 1)
        visual_mode_group_layout.addWidget(self.visual_mode_landmark_radio, 0, 1, 1, 1)
        visual_mode_group_layout.addWidget(self.visual_mode_path_radio, 0, 2, 1, 1)
        visual_mode_group.setLayout(visual_mode_group_layout)        
        # target size
        target_size_label = QLabel("Target Size:")
        self.target_size_1x1_radio = QRadioButton("1x1")
        self.target_size_1x1_radio.setChecked(True)
        self.target_size_2x2_radio = QRadioButton("2x2")
        self.target_size_3x3_radio = QRadioButton("3x3")
        target_size_radio_layout = QHBoxLayout()
        target_size_radio_layout.addWidget(target_size_label)
        target_size_radio_layout.addWidget(self.enable_visual_radio)
        target_size_radio_layout.addWidget(self.disable_visual_radio)
        target_size_group = QGroupBox()
        target_size_group.setLayout(target_size_radio_layout)
        # foreground intensity
        visual_foreground_intensity_label = QLabel("Foreground Intensity:")
        self.visual_foreground_intensity_line_edit = QLineEdit("255")
        # background intensity
        visual_background_intensity_label = QLabel("Background Intensity:")
        self.visual_background_intensity_line_edit = QLineEdit("13")
        # blink rate
        visual_blink_rate_label = QLabel("Visual Blink Rate:")
        self.visual_blink_rate_line_edit = QLineEdit("0")
        # group layout
        visual_layout = QGridLayout()
        visual_layout.addWidget(enable_visual_radio_group, 0, 0, 1, 3)
        visual_layout.addWidget(target_size_group, 1, 0, 1, 3)
        visual_layout.addWidget(visual_foreground_intensity_label, 1, 0, 1, 1)
        visual_layout.addWidget(self.visual_foreground_intensity_line_edit, 1, 1, 1, 2)
        visual_layout.addWidget(visual_background_intensity_label, 2, 0, 1, 1)
        visual_layout.addWidget(self.visual_background_intensity_line_edit, 2, 1, 1, 2)
        visual_layout.addWidget(visual_blink_rate_label, 3, 0, 1, 1)
        visual_layout.addWidget(self.visual_blink_rate_line_edit, 3, 1, 1, 2)
        visual_group = QGroupBox("Visual")
        visual_group.setLayout(visual_layout)

        # haptics settings
        # haptics enable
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
        # haptics mode
        haptics_mode_group = QGroupBox()
        haptics_mode_group_layout = QGridLayout()
        self.haptics_mode_label = QLabel("Haptic Mode: ")
        self.haptics_mode_landmark_radio = QRadioButton("Landmark")
        self.haptics_mode_landmark_radio.setChecked(True)
        self.haptics_mode_landmark_radio.toggled.connect(self.haptics_landmark_toggled)
        self.haptics_mode_path_radio = QRadioButton("Path")
        self.haptics_mode_path_radio.toggled.connect(self.haptics_path_toggled)
        haptics_mode_group_layout.addWidget(self.haptics_mode_label, 0, 0, 1, 1)
        haptics_mode_group_layout.addWidget(self.haptics_mode_landmark_radio, 0, 1, 1, 1)
        haptics_mode_group_layout.addWidget(self.haptics_mode_path_radio, 0, 2, 1, 1)
        haptics_mode_group.setLayout(haptics_mode_group_layout)
        # update rate
        haptics_update_label = QLabel("Update Rate:")
        self.haptics_update_line_edit = QLineEdit("6")
        # inverted-y
        haptics_invert_y_label = QLabel("Invert Y:")
        self.haptics_invert_y_enable_radio = QRadioButton("Enable")
        self.haptics_invert_y_disable_radio = QRadioButton("Disable")
        self.haptics_invert_y_disable_radio.setChecked(True) 
        # group layout
        haptics_layout = QGridLayout()
        haptics_layout.addWidget(haptics_enable_group, 0, 0, 1, 3)
        haptics_layout.addWidget(haptics_mode_group, 1, 0, 1, 3)
        haptics_layout.addWidget(haptics_invert_y_label, 2, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_invert_y_enable_radio, 2, 1, 1, 1)
        haptics_layout.addWidget(self.haptics_invert_y_disable_radio, 2, 2, 1, 1)
        haptics_layout.addWidget(haptics_update_label, 3, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_update_line_edit, 3, 1, 1, 2)        
        haptics_group = QGroupBox("Haptics")
        haptics_group.setLayout(haptics_layout)


        # audio settings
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

        # overall layout
        experiment_settings_layout = QGridLayout()
        experiment_settings_layout.addWidget(visual_group, 0, 0, 1, 1)
        experiment_settings_layout.addWidget(haptics_group, 1, 0, 1, 1)
        experiment_settings_layout.addWidget(audio_group, 2, 0, 1, 1)
        self.setLayout(experiment_settings_layout)
    

    def state_changed(self):
        """
        Inform parent widget that a GUI value has been changed by the GUI user
        """
        self.widget_parent.state_changed()


    def get_state(self, settings: UpdateSettingsRequest):
        """
        Update the settings argument with the state info of this widget
        """

        # visual
        # enable
        if self.enable_visual_radio.isChecked():
            settings.enable_visual_feedback = True
        else:
            settings.enable_visual_feedback = False     
        # target size
        if self.target_size_1x1_radio.isChecked():
            settings.visual_landmark_size = 1
        elif self.target_size_2x2_radio.isChecked():
            settings.visual_landmark_size = 2
        elif self.target_size_3x3_radio.isChecked():
            settings.visual_landmark_size = 3                        
        else:
            assert(False)
        # foreground intensity
        settings.visual_intensity = int(self.visual_foreground_intensity_line_edit.text())
        # background intensity
        settings.visual_background = int(self.visual_background_intensity_line_edit.text())
        # blink rate
        settings.visual_blink_rate = float(self.visual_background_intensity_line_edit.text())

        # haptics
        # enable
        if self.enable_haptics_radio.isChecked():
            settings.enable_haptic_feedback = True
        else:
            settings.enable_haptic_feedback = False      
        # haptics mode
        if self.haptics_mode_landmark_radio.isChecked():
            settings.visual_landmark_size = 1
        elif self.haptics_mode_path_radio.isChecked():
            settings.visual_landmark_size = 2
        elif self.target_size_3x3_radio.isChecked():
            settings.visual_landmark_size = 3                        
        else:
            assert(False)
        haptics_mode_group = QGroupBox()
        haptics_mode_group_layout = QGridLayout()
        self.haptics_mode_label = QLabel("Haptics Mode: ")
        self.haptics_mode_landmark_radio = QRadioButton("Landmark")
        self.haptics_mode_landmark_radio.setChecked(True)
        self.haptics_mode_landmark_radio.toggled.connect(self.haptics_landmark_toggled)
        self.haptics_mode_path_radio = QRadioButton("Path")
        self.haptics_mode_path_radio.toggled.connect(self.haptics_path_toggled)
        haptics_mode_group_layout.addWidget(self.haptics_mode_label, 0, 0, 1, 1)
        haptics_mode_group_layout.addWidget(self.haptics_mode_landmark_radio, 0, 1, 1, 1)
        haptics_mode_group_layout.addWidget(self.haptics_mode_path_radio, 0, 2, 1, 1)
        haptics_mode_group.setLayout(haptics_mode_group_layout)
        # update rate
        haptics_update_label = QLabel("Update Rate:")
        self.haptics_update_line_edit = QLineEdit("6")
        # inverted-y
        haptics_invert_y_label = QLabel("Invert Y:")
        self.haptics_invert_y_enable_radio = QRadioButton("Enable")
        self.haptics_invert_y_disable_radio = QRadioButton("Disable")
        self.haptics_invert_y_disable_radio.setChecked(True)         

        return settings


    def set_state(self, settings: UpdateSettingsRequest):
        """
        Set widget values to the argument settings
        Returns
            True:   settings changed
            False:  no settings changed
        """

        state_changed = False
        
        # landmark visibility
        if settings.landmark_visibility == "All" and not self.visibility_all_radio.isChecked():
            self.visibility_all_radio.setChecked(True)
            self.visibility_target_radio.setChecked(False)
            self.visibility_none_radio.setChecked(False)
            state_changed = True
        elif settings.landmark_visibility == "Selected" and not self.visibility_target_radio.isChecked():
            self.visibility_all_radio.setChecked(False)
            self.visibility_target_radio.setChecked(True)
            self.visibility_none_radio.setChecked(False)
            state_changed = True
        elif settings.landmark_visibility == "None" and not self.visibility_none_radio.isChecked():
            self.visibility_all_radio.setChecked(False)
            self.visibility_target_radio.setChecked(False)
            self.visibility_none_radio.setChecked(True)
            state_changed = True
        else:
            assert(False)

        return state_changed


    #update gui to reflect the response from service call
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
        self.distance_threshold_line_edit.setText(str(self.settings_tab.landmark_dist_thresh))
        self.speech_period_line_edit.setText(str(self.settings_tab.speech_period))        

        if self.settings_tab.haptics_invert_y == True:
            self.haptics_invert_y_enable_radio.setChecked(True)
            self.haptics_invert_y_disable_radio.setChecked(False)
        else:
            self.haptics_invert_y_enable_radio.setChecked(False)
            self.haptics_invert_y_disable_radio.setChecked(True)

    def handle_update_settings(self):
        self.feedback_visual_intensity_line_edit.setText(str(self.settings_tab.visual_intensity))
        self.feedback_visual_blink_rate_line_edit.setText(str(self.settings_tab.visual_blink_rate))
        self.feedback_visual_background_line_edit.setText(str(self.settings_tab.visual_background))

        if self.settings_tab.visual_landmark_size == 1:
            self.feedback_visual_1x1_radio.setChecked(True)
            self.feedback_visual_2x2_radio.setChecked(False)
            self.feedback_visual_3x3_radio.setChecked(False)
        elif self.settings_tab.visual_landmark_size == 2:
            self.feedback_visual_1x1_radio.setChecked(False)
            self.feedback_visual_2x2_radio.setChecked(True)
            self.feedback_visual_3x3_radio.setChecked(False)
        else:
            self.feedback_visual_1x1_radio.setChecked(False)
            self.feedback_visual_2x2_radio.setChecked(False)
            self.feedback_visual_3x3_radio.setChecked(True)


    #haptics settings toggled callback functions
    def haptics_landmark_toggled(self):
        if self.haptics_mode_landmark_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.haptic_path = False
            self.experiment_tab.gui_window.settings_tab.updateSettings()

    def haptics_path_toggled(self):
        if self.haptics_mode_path_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.haptic_path = True
            self.experiment_tab.gui_window.settings_tab.updateSettings()