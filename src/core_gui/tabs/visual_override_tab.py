# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import numpy as np

# custom modules
from widget_base import WidgetBase
from groups.landmark_control import LandmarkControl
from groups.nav_control import NavControl
from groups.waypoint_selector import WaypointSelector
from groups.feedback_settings import FeedbackSettingsGroup
from groups.visual_override import VisualOverride
from groups.audio_control import AudioControl
from groups.map_control import MapControl



################################################################################
# Main Core GUI
################################################################################

class VisualOverrideTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent
        self.build_widget()


    def build_widget(self):

        # child widgets
        #self.camera_view = CameraView(self)
        self.visual_override = VisualOverride(self)

        # WidgetBase
        self.widget_children.append(self.visual_override)

        # widget layout
        main_layout = QGridLayout()
        main_layout.setAlignment(Qt.AlignTop)
        main_layout.addWidget(self.visual_override, 0, 0, 1, 1)

        self.setLayout(main_layout)