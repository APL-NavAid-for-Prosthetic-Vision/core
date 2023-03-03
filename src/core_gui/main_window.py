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
from sensor_window import SensorWindow
from tabs.experiment_tab import ExperimentTab
from tabs.visual_override_tab import VisualOverrideTab
from tabs.settings_tab import SettingsTab


class MainWindow(WidgetBase, QMainWindow):
    
    def __init__(self, node, sensor_window):
        
        WidgetBase.__init__(self, node)
        QMainWindow.__init__(self)
        
        self.gui_node = node
        
        self.build_widget(sensor_window)


    def build_widget(self, sensor_window):

        # widget children
        self.sensor_window = sensor_window
        self.experiment_tab = ExperimentTab(self)
        self.visual_override_tab = VisualOverrideTab(self)

        # WidgetBase
        self.widget_children.append(self.sensor_window)
        self.widget_children.append(self.experiment_tab)
        self.widget_children.append(self.visual_override_tab)
        
        # Tabbed Group
        self.tabs = QTabWidget()
        self.tabs.addTab(self.experiment_tab, "Experiment")
        self.tabs.addTab(self.visual_override_tab, "Visual Override")

        # widget layout
        central_layout = QGridLayout()
        central_layout.setAlignment(Qt.AlignTop)
        central_layout.addWidget(self.sensor_window, 0, 0, 1, 1)
        central_layout.addWidget(self.tabs, 0, 1, 1, 1)

        # Central Widget
        self.central_widget = QWidget()
        self.central_widget.setLayout(central_layout)

        # Set Main Window's central widget
        self.setCentralWidget(self.central_widget)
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