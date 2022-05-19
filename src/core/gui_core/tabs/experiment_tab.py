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

class ExperimentTab(QWidget, WidgetBase): 

    def __init__(self, parent):
        super().__init__() 
        WidgetBase.__init__(parent)

        self.gui_window = parent

        self.build_widget()

        # TODO: remove?
        # show all the widgets 
        self.update() 
        self.show() 


    def build_widget(self):

        # child widgets
        self.camera_view = CameraView(self)
        self.visual_visualization = VisualVisualization(self)
        self.landmark_selector = LandmarkSelector(self)
        self.visual_override = VisualOverride(self)
        self.nav_control = NavControl(self)
        self.audio_control = AudioControl(self)
        
        # WidgetBase
        self.widget_children.append(self.camera_view)
        self.widget_children.append(self.visual_visualization)
        self.widget_children.append(self.landmark_selector)
        self.widget_children.append(self.visual_override)
        self.widget_children.append(self.nav_control)
        self.widget_children.append(self.audio_control)

        # widget layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.camera_view, 0, 0, 1, 1)
        main_layout.addWidget(self.visual_visualization, 0, 1, 1, 1)
        main_layout.addWidget(self.landmark_selector, 0, 2, 4, 1)
        main_layout.addWidget(self.visual_override, 1, 0, 2, 1)
        main_layout.addWidget(self.nav_control, 2, 1, 1, 1)
        main_layout.addWidget(self.audio_control, 3, 1, 1, 1)
        self.setLayout(main_layout)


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


# TODO: remove?
# create pyqt5 app 
if __name__ == '__main__':

    # Q Application
    App = QApplication(sys.argv) 

    # create the instance of our Window 
    #gui = DriverExperimentsTab() 
    gui = ExperimentTab()
    # start the app 
    sys.exit(App.exec()) 
