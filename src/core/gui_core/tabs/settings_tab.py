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

from core.srv import GUISettings, GUISettingsRequest
from widget_base import WidgetBase


class SettingsTab(WidgetBase, QWidget):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent
        
        self.build_widget()


    def build_widget(self):

        # child widgets
        self.feedback_settings_group = FeedbackSettingsGroup(self)        
        # WidgetBase
        self.widget_children.append(self.feedback_settings_group)

        # # update settings button
        # self.update_settings_button = QPushButton("Update Settings")
        # self.update_settings_button.clicked.connect(self.GUISettings)
        
        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(self.feedback_settings_group)
        #layout.addWidget(self.update_settings_button)
        self.setLayout(layout)
    