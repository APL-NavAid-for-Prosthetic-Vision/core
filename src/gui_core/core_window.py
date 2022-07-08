# pyqt modules
from curses.ascii import LF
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


class CoreWindow(WidgetBase, QMainWindow):
    
    def __init__(self, node):
        
        WidgetBase.__init__(self, node)
        QMainWindow.__init__(self)
        
        self.gui_node = node
        
        self.build_widget()


    def build_widget(self):

        # widget children
        self.experiment_tab = ExperimentTab(self)
        #self.settings_tab = SettingsTab(self)
        # WidgetBase
        self.widget_children.append(self.experiment_tab)
        #self.widget_children.append(self.settings_tab)

        # widget layout
        self.tabs = QTabWidget()
        self.tabs.addTab(self.experiment_tab, "Experiment")
        #self.tabs.addTab(self.settings_tab, "Settings")
        self.setCentralWidget(self.tabs)
        self.show()


# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = CoreWindow(None)
#     core_window.update()
#     core_window.show()
#     App.exec()