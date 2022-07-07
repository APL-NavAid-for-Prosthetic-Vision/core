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
from groups.landmark_selector import LandmarkSelector
from groups.feedback_settings import FeedbackSettingsGroup
from groups.visual_override import VisualOverride
from groups.nav_control import NavControl
from groups.audio_control import AudioControl
#from groups.camera_view import CameraView
#from groups.visual_feedback_visualization import VisualFeedbackVisualization
#from groups.landmark_selector import LandmarkSelector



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
        self.landmark_selector = LandmarkSelector(self)
        self.nav_control = NavControl(self)
        self.audio_control = AudioControl(self)
        # WidgetBase
        self.widget_children.append(self.visual_override)
        self.widget_children.append(self.landmark_selector)
        self.widget_children.append(self.nav_control)
        self.widget_children.append(self.audio_control)

        # child widgets
        self.feedback_settings_group = FeedbackSettingsGroup(self)        
        # WidgetBase
        self.widget_children.append(self.feedback_settings_group)

        # widget layout
        main_layout = QGridLayout()
        main_layout.setAlignment(Qt.AlignTop)
        main_layout.addWidget(self.landmark_selector, 0, 2, 2, 1)
        main_layout.addWidget(self.visual_override, 0, 0, 2, 1)
        main_layout.addWidget(self.nav_control, 0, 1, 1, 1)
        main_layout.addWidget(self.audio_control, 1, 1, 1, 1)
        main_layout.addWidget(self.feedback_settings_group, 2, 0, 1, 3)

        self.setLayout(main_layout)
