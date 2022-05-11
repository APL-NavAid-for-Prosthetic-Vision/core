# pyqt modules
from pickle import NONE
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

import rospy
from core.srv import *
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
    
    def __init__(self, node):
        
        super().__init__()
        self.gui_node = node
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
            
            
            query_service = rospy.ServiceProxy('/core/update_settings', UpdateSettings)
            
            settings_request = UpdateSettingsRequest(
                False,
                self.settings_tab.override_visual_feedback,
                self.settings_tab.enable_visual_feedback, 
                self.settings_tab.enable_haptic_feedback,
                self.settings_tab.enable_audio_feedback,
                self.settings_tab.visual_horiz_fov,
                self.settings_tab.visual_vert_fov,
                self.settings_tab.landmark_visibility,
                self.settings_tab.visual_intensity,
                self.settings_tab.visual_background,
                self.settings_tab.visual_landmark_size,
                self.settings_tab.visual_blink_rate,
                self.settings_tab.haptic_update_rate,
                self.settings_tab.haptic_path,
                self.settings_tab.haptics_invert_y,
                self.settings_tab.landmark_dist_thresh,
                self.settings_tab.speech_period
            )
            
            settings_response = query_service(settings_request)

            self.settings_tab.handle_settings_response(settings_response)
            self.experiment_tab.handle_settings_response(settings_response)
            
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return
    
    def request_settings_service_call(self):
        try:
            query_service = rospy.ServiceProxy('/core/update_settings', UpdateSettings)
            settings_request = UpdateSettingsRequest(request_settings=True)
            # settings_request.request_settings = True
            # settings_request = UpdateSettingsRequest(
            #     True,
            #     False,
            #     False,
            #     False,
            #     False,
            #     0,
            #     0,
            #     0,
            #     0,
            #     0,
            #     '',
            #     0,
            #     '',
            #     False,
            #     False
            # )

        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return None

        settings_response = query_service(settings_request)
        return settings_response


if __name__ == '__main__':
    
    App = QApplication(sys.argv) 

    core_window = CoreWindow(None)

    App.exec()