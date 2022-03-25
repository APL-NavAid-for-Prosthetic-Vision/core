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

    def updateSettings(self):
        self.override_feedback = self.gui_window.experiment_tab.stim_cont.getOverride()
        self.haptics = self.experiment_settings_group.enable_haptics_radio.isChecked()
        self.argus = self.experiment_settings_group.enable_argus_radio.isChecked()
        self.audio = self.experiment_settings_group.enable_audio_radio.isChecked()
        self.haptics_update_rate = int(self.experiment_settings_group.haptics_update_line_edit.text())
        self.haptics_horiz_fov = int(self.experiment_settings_group.haptics_horiz_fov_line_edit.text())
        self.haptics_vert_fov = int(self.experiment_settings_group.haptics_vert_fov_line_edit.text())
        self.argus_horiz_fov = int(self.experiment_settings_group.argus_horiz_fov_line_edit.text())
        self.argus_vert_fov = int(self.experiment_settings_group.argus_vert_fov_line_edit.text()) 
        self.visual_intensity = int(self.feedback_settings_group.feedback_visual_intensity_line_edit.text())
        self.visual_background = int(self.feedback_settings_group.feedback_visual_background_line_edit.text())
        if self.feedback_settings_group.feedback_visual_1x1_radio.isChecked():
            self.visual_size = '1x1'
        elif self.feedback_settings_group.feedback_visual_2x2_radio.isChecked():
            self.visual_size = '2x2'
        else:
            self.visual_size = '3x3'

        self.gui_window.update_settings_service_call()
        


        



        