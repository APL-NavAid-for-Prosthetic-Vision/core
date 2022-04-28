import rospy
# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

sys.path.insert(0, "../" + os.path.dirname(__file__))

from groups.experiment_settings import ExperimentSettingsGroup
from groups.feedback_settings import FeedbackSettingsGroup
from groups.stim_vis import StimVis


class DriverSettingsTab(QWidget):


    def __init__(self, window):
        super().__init__()
        self.gui_window = window
        
        layout = QGridLayout()
        self.experiment_settings_group = ExperimentSettingsGroup(self)
        self.feedback_settings_group = FeedbackSettingsGroup(self)
        self.stim_vis = StimVis(window.experiment_tab)
        self.update_settings_button = QPushButton("Update Settings")
        self.update_settings_button.clicked.connect(self.updateSettings)
        layout.addWidget(self.experiment_settings_group, 0, 0, 2, 1)
        layout.addWidget(self.feedback_settings_group, 1, 1, 1, 1)
        layout.addWidget(self.update_settings_button, 2, 0, 1, 2)
        layout.addWidget(self.stim_vis, 0, 1, 1, 1)
        self.setLayout(layout)

        if self.gui_window.gui_node != None:
            self.init_settings()
    
    


    def request_settings(self):
        settings_response = self.gui_window.request_settings_service_call()
        self.handle_settings_response(settings_response)
        self.gui_window.experiment_tab.handle_settings_response(settings_response)

    #initializing settings
    def init_settings(self):
        self.override_visual_feedback = self.gui_window.experiment_tab.stim_cont.getOverride()
        self.enable_haptic_feedback = self.experiment_settings_group.enable_haptics_radio.isChecked()
        self.enable_visual_feedback = self.experiment_settings_group.enable_visual_radio.isChecked()
        self.enable_audio_feedback = self.experiment_settings_group.enable_audio_radio.isChecked()
        self.haptic_update_rate = float(self.experiment_settings_group.haptics_update_line_edit.text())
        self.visual_horiz_fov = float(self.experiment_settings_group.visual_horiz_fov_line_edit.text())
        self.visual_vert_fov = float(self.experiment_settings_group.visual_vert_fov_line_edit.text()) 
        self.visual_intensity = int(self.feedback_settings_group.feedback_visual_intensity_line_edit.text())
        self.visual_background = int(self.feedback_settings_group.feedback_visual_background_line_edit.text())
        if self.feedback_settings_group.feedback_visual_1x1_radio.isChecked():
            self.visual_landmark_size = 1
        elif self.feedback_settings_group.feedback_visual_2x2_radio.isChecked():
            self.visual_landmark_size = 2
        else:
            self.visual_landmark_size = 3
        self.visual_blink_rate = float(self.feedback_settings_group.feedback_visual_blink_rate_line_edit.text())
        self.landmark_visibility = 'all'
        self.haptic_path = False
        self.haptics_invert_y = self.experiment_settings_group.haptics_invert_y_enable_radio.isChecked()
        self.landmark_dist_thresh = float(self.experiment_settings_group.distance_threshold_line_edit.text())
        self.speech_period = float(self.experiment_settings_group.speech_period_line_edit.text())

        self.request_settings()
    
    #get data from gui input and update settings, then call service call
    def updateSettings(self):
        
        self.override_visual_feedback = self.gui_window.experiment_tab.stim_cont.getOverride()
        self.enable_haptic_feedback = self.experiment_settings_group.enable_haptics_radio.isChecked()
        self.enable_visual_feedback = self.experiment_settings_group.enable_visual_radio.isChecked()
        self.enable_audio_feedback = self.experiment_settings_group.enable_audio_radio.isChecked()
        self.haptic_update_rate = float(self.experiment_settings_group.haptics_update_line_edit.text())
        self.visual_horiz_fov = float(self.experiment_settings_group.visual_horiz_fov_line_edit.text())
        self.visual_vert_fov = float(self.experiment_settings_group.visual_vert_fov_line_edit.text()) 
        self.visual_intensity = int(self.feedback_settings_group.feedback_visual_intensity_line_edit.text())
        self.visual_background = int(self.feedback_settings_group.feedback_visual_background_line_edit.text())
        if self.feedback_settings_group.feedback_visual_1x1_radio.isChecked():
            self.visual_landmark_size = 1
        elif self.feedback_settings_group.feedback_visual_2x2_radio.isChecked():
            self.visual_landmark_size = 2
        else:
            self.visual_landmark_size = 3
        self.visual_blink_rate = float(self.feedback_settings_group.feedback_visual_blink_rate_line_edit.text())
        self.haptics_invert_y = self.experiment_settings_group.haptics_invert_y_enable_radio.isChecked()
        self.landmark_dist_thresh = float(self.experiment_settings_group.distance_threshold_line_edit.text())
        self.speech_period = float(self.experiment_settings_group.speech_period_line_edit.text())
        self.gui_window.update_settings_service_call()
        
    #update settings from response from service call
    def handle_settings_response(self, settings_response):
        
        self.override_visual_feedback = settings_response.override_visual_feedback
        self.enable_haptic_feedback = settings_response.enable_haptic_feedback
        self.enable_visual_feedback = settings_response.enable_visual_feedback
        self.enable_audio_feedback = settings_response.enable_audio_feedback
        self.haptic_update_rate = settings_response.haptic_update_rate
        self.visual_horiz_fov = settings_response.visual_horiz_fov
        self.visual_vert_fov = settings_response.visual_vert_fov
        self.visual_intensity = settings_response.visual_intensity
        self.visual_background = settings_response.visual_background
        self.visual_landmark_size = settings_response.visual_landmark_size
        self.visual_blink_rate = settings_response.visual_blink_rate
        self.landmark_visibility = settings_response.landmark_visibility
        self.haptic_path = settings_response.haptic_path
        self.haptics_invert_y = settings_response.haptics_invert_y
        self.landmark_dist_thresh = settings_response.landmark_dist_thresh
        self.speech_period = settings_response.speech_period

        self.experiment_settings_group.handle_update_settings()
        self.feedback_settings_group.handle_update_settings()
        


        



        