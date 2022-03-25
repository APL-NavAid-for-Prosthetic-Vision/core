# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

import rospy

# custom modules
sys.path.insert(0, os.path.dirname(__file__))
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget
from groups.image_grid import ImageGrid
from groups.stim_cont import StimCont
from groups.frame_seq_cont import FrameSeqCont

from groups.stim_vis import StimVis
from groups.landmark_selector_win import LandmarkSelectorWindow
from tabs.driver_experiment_tab import DriverExperimentTab
from tabs.driver_settings_tab import DriverSettingsTab


class CoreWindow(QMainWindow):
    
    def __init__(self):
        
        super().__init__()
        self.title = 'PyQt5 tabs'
        self.tabs = QTabWidget()
        self.experiment_tab = DriverExperimentTab(self)
        self.settings_tab = DriverSettingsTab(self)
        self.tabs.addTab(self.experiment_tab, "Experiment")
        self.tabs.addTab(self.settings_tab, "Settings")

        self.setCentralWidget(self.tabs)
        self.show()

    def update_settings_service_call(self):
        try:
            #query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            query_service = rospy.ServiceProxy('/rtabmap/selected_landmarks', SelectedLandmarks)
            #resp1 = query_service(LandmarksQueryRequest(False, 20.0))
            resp1 = query_service(SelectedLandmarksRequest(True))
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return

if __name__ == '__main__':
    
    App = QApplication(sys.argv) 

    core_window = CoreWindow()

    App.exec()