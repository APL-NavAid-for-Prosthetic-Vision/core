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
from widget_base import WidgetBase
from tabs.experiment_tab import ExperimentTab
from tabs.settings_tab import SettingsTab


class CoreWindow(QMainWindow, WidgetBase):
    
    def __init__(self, node):
        
        super().__init__()
        WidgetBase.__init()

        self.build_widget()
        self.gui_node = node


    def build_widget(self):

        self.title = 'PyQt5 tabs'
        self.experiment_tab = ExperimentTab(self)
        self.settings_tab = SettingsTab(self)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.experiment_tab, "Experiment")
        self.tabs.addTab(self.settings_tab, "Settings")
        self.setCentralWidget(self.tabs)
        self.show()


if __name__ == '__main__':
    
    App = QApplication(sys.argv) 
    core_window = CoreWindow(None)
    App.exec()