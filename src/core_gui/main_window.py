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
from tabs.main_tab import MainTab
from tabs.vision_override_tab import VisionOverrideTab
from tabs.vision_cfg_tab import VisionCfgTab


class MainWindow(WidgetBase, QMainWindow):
    
    def __init__(self, node, sensor_window):
        
        WidgetBase.__init__(self, node)
        QMainWindow.__init__(self)
        
        self.gui_node = node
        
        self.build_widget(sensor_window)


    def build_widget(self, sensor_window):

        # widget children
        self.sensor_window = sensor_window
        self.main_tab = MainTab(self)
        self.vision_cfg_tab = VisionCfgTab(self)
        self.vision_override_tab = VisionOverrideTab(self)

        # WidgetBase
        self.widget_children.append(self.sensor_window)
        self.widget_children.append(self.main_tab)
        self.widget_children.append(self.vision_cfg_tab)
        self.widget_children.append(self.vision_override_tab)
        
        # Tabbed Group
        self.tabs = QTabWidget()
        self.tabs.addTab(self.main_tab, "Main")
        self.tabs.addTab(self.vision_cfg_tab, "Vision Stim")
        self.tabs.addTab(self.vision_override_tab, "Vision Override")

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