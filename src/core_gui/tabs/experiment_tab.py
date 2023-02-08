# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import numpy as np

# custom modules
from core.srv import GUISettingsRequest
from widget_base import WidgetBase
from groups.landmark_control import LandmarkSelector
from groups.nav_control import NavControl
from groups.waypoint_selector import WaypointSelector
from groups.feedback_settings import FeedbackSettingsGroup
from groups.visual_override import VisualOverride
from groups.audio_control import AudioControl
from groups.rtabmap_control import MapControl



################################################################################
# Main Core GUI
################################################################################

class ExperimentTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent
        self.build_widget()


    def build_widget(self):

        # child widgets
        #self.camera_view = CameraView(self)
        self.visual_override = VisualOverride(self)
        self.landmark_control = LandmarkSelector(self)
        self.nav_control = NavControl(self)
        self.waypoint_selector = WaypointSelector(self)
        self.audio_control = AudioControl(self)
        self.map_control = MapControl(self)
        self.feedback_settings_group = FeedbackSettingsGroup(self) 

        # WidgetBase
        self.widget_children.append(self.visual_override)
        self.widget_children.append(self.landmark_control)
        self.widget_children.append(self.nav_control)
        self.widget_children.append(self.waypoint_selector)
        self.widget_children.append(self.map_control)
        self.widget_children.append(self.audio_control)
        self.widget_children.append(self.feedback_settings_group)

        # widget layout
        main_layout = QGridLayout()
        main_layout.setAlignment(Qt.AlignTop)
        main_layout.addWidget(self.visual_override,         0, 0, 3, 1)
        main_layout.addWidget(self.map_control,             0, 1, 1, 1)
        main_layout.addWidget(self.audio_control,           1, 1, 1, 1)
        main_layout.addWidget(self.landmark_control,        0, 2, 3, 1)
        main_layout.addWidget(self.nav_control,             0, 3, 2, 1)
        main_layout.addWidget(self.waypoint_selector,       2, 3, 1, 1)
        main_layout.addWidget(self.feedback_settings_group, 3, 0, 1, 4)

        self.setLayout(main_layout)