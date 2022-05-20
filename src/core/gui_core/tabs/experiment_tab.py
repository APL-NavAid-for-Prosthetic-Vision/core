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
from core.gui_core.groups.landmark_selector import LandmarkSelector
from groups.camera_view import CameraView
from groups.image_grid import ImageGrid
from groups.visual_visualization import VisualVisualization
from groups.visual_override import VisualOverride
from groups.nav_control import NavControl
from groups.audio_control import AudioControl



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
        self.camera_view = CameraView(self)
        self.visual_override = VisualOverride(self) # spaghetti: must come before VisualVisualization
        self.visual_visualization = VisualVisualization(self)
        self.landmark_selector = LandmarkSelector(self)
        self.nav_control = NavControl(self)
        self.audio_control = AudioControl(self)
        # WidgetBase
        self.widget_children.append(self.camera_view)
        self.widget_children.append(self.visual_override)
        self.widget_children.append(self.visual_visualization)
        self.widget_children.append(self.landmark_selector)
        self.widget_children.append(self.nav_control)
        self.widget_children.append(self.audio_control)

        # widget layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.camera_view, 0, 0, 1, 1)
        main_layout.addWidget(self.visual_visualization, 0, 1, 1, 1)
        main_layout.addWidget(self.landmark_selector, 0, 2, 3, 1)
        main_layout.addWidget(self.visual_override, 1, 0, 2, 1)
        main_layout.addWidget(self.nav_control, 1, 1, 1, 1)
        main_layout.addWidget(self.audio_control, 2, 1, 1, 1)
        self.setLayout(main_layout)
