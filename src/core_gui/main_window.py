# pyqt modules
from curses.ascii import LF
from pickle import NONE
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *


# python modules
import sys 

import rospy

# custom modules
from core.srv import *

# custom gui modules
from widget_base import WidgetBase
from tabs.experiment_tab import ExperimentTab
from tabs.visual_override_tab import VisualOverrideTab
from tabs.settings_tab import SettingsTab


class MainWindow(WidgetBase, QMainWindow):
    
    def __init__(self, node):
        
        WidgetBase.__init__(self, node)
        QMainWindow.__init__(self)
        
        self.gui_node = node
        
        self.build_widget()


    def build_widget(self):

        # widget children
        self.experiment_tab = ExperimentTab(self)
        self.visual_override_tab = VisualOverrideTab(self)
        #self.settings_tab = SettingsTab(self)
        # WidgetBase
        self.widget_children.append(self.experiment_tab)
        #self.widget_children.append(self.settings_tab)

        # widget layout
        self.tabs = QTabWidget()
        self.tabs.addTab(self.experiment_tab, "Experiment")
        self.tabs.addTab(self.visual_override_tab, "Visual Override")
        #self.tabs.addTab(self.settings_tab, "Settings")
        self.setCentralWidget(self.tabs)
        self.show()


    def closeEvent(self, event):
        print('Closing Qt App')
        sys.exit(0)
  

# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     main_window = MainWindow(None)
#     main_window.update()
#     main_window.show()
#     App.exec()