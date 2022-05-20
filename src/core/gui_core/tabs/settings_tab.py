import rospy
# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

from core.gui_core.groups.feedback_settings import FeedbackSettingsGroup
from groups.feedback_settings import FeedbackSettingsGroup
from core.gui_core.groups.visual_visualization import VisualVisualization

from core.srv import GUISettingsRequest
from widget_base import WidgetBase


class SettingsTab(QWidget, WidgetBase):

    def __init__(self, parent):

        super().__init__()
        WidgetBase.__init(parent)

        self.gui_window = parent
        
        self.build_widget()


    def build_widget(self):

        # child widgets
        self.feedback_settings_group = FeedbackSettingsGroup(self)        
        self.visual_visualization = VisualVisualization(self.gui_window.experiment_tab)  # TODO: remove?
        
        # WidgetBase
        self.widget_children.append(self.feedback_settings_group)
        self.widget_children.append(self.visual_visualization)

        # update settings button
        self.update_settings_button = QPushButton("Update Settings")
        self.update_settings_button.clicked.connect(self.GUISettings)
        
        # widget layout
        layout = QGridLayout()
        layout.addWidget(self.feedback_settings_group, 0, 0, 2, 1)
        layout.addWidget(self.visual_visualization, 0, 1, 1, 1)
        layout.addWidget(self.update_settings_button, 2, 0, 1, 2)
        self.setLayout(layout)
    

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
        state_change = WidgetBase.set_state(settings)
        return state_change


    def get_state(self, settings):
        """
        Copy state information from this widget to corresponding fields of the 
        settings argument
        """
        # propagate to widget children
        settings = WidgetBase.get_state(settings)
        return settings
