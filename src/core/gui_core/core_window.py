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

# custom modules
from core.srv import *

# custom gui modules
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget
from groups.image_grid import ImageGrid
from core.src.core.gui_core.groups.stimulation_control import StimCont
from groups.frame_seq_cont import FrameSeqCont

from groups.stim_vis import StimVis
from groups.landmark_selector_win import LandmarkSelectorWindow
from core.src.core.gui_core.tabs.experiment_tab import ExperimentTab
from core.src.core.gui_core.tabs.settings_tab import SettingsTab




class CoreWindow(QMainWindow):
    
    def __init__(self, node):
        
        super().__init__()
        self.gui_node = node
        self.title = 'PyQt5 tabs'
        self.tabs = QTabWidget()
        self.experiment_tab = ExperimentTab(self)
        self.settings_tab = SettingsTab(self)
        self.tabs.addTab(self.experiment_tab, "Experiment")
        self.tabs.addTab(self.settings_tab, "Settings")

        self.setCentralWidget(self.tabs)
        self.show()

    #service call to update settings dynamically
    def update_settings_service_call(self):
        try:
            
            
            query_service = rospy.ServiceProxy('/core/update_settings', UpdateSettings)
            
            settings_request = UpdateSettingsRequest()
            settings_request.request_settings = False


            settings_request.enable_visual_feedback =
            settings_request.enable_haptic_feedback =
            settings_request.enable_audio_feedback = 
            settings_request.visual_intensity = 
            settings_request.visual_background = 
            settings_request.visual_landmark_size = 
            settings_request.visual_blink_rate = 
            settings_request.haptic_update_rate = 
            settings_request.haptic_path = 
            settings_request.haptics_invert_y = 
            settings_request.landmark_dist_thresh = 
            settings_request.speech_period =
            
            settings_response = query_service(settings_request)

            self.settings_tab.handle_settings_response(settings_response)
            self.experiment_tab.handle_settings_response(settings_response)
            
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return
    
    #service call to only request settings, not set settings
    def request_settings_service_call(self):
        try:
            query_service = rospy.ServiceProxy('/core/update_settings', UpdateSettings)
            settings_request = UpdateSettingsRequest(request_settings=True)

        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return None

        settings_response = query_service(settings_request)
        return settings_response


if __name__ == '__main__':
    
    App = QApplication(sys.argv) 

    core_window = CoreWindow(None)

    App.exec()