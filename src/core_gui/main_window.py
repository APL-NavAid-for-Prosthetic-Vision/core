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
from tabs.vision_stim_tab import VisionStimTab
from tabs.feedback_settings_tab import FeedbackSettingsTab
from tabs.vision_override_tab import VisionOverrideTab


class MainWindow(WidgetBase, QMainWindow):
    
    def __init__(self, node, sensor_display):
        
        WidgetBase.__init__(self, node)
        QMainWindow.__init__(self)
        
        self.build_widget(sensor_display)


    def build_widget(self, sensor_display):

        # widget children
        self.sensor_display = sensor_display
        self.main_tab = MainTab(self)
        self.feedback_settings_tab = FeedbackSettingsTab(self)
        self.vision_stim_tab = VisionStimTab(self)
        self.vision_override_tab = VisionOverrideTab(self)

        # WidgetBase
        self.widget_children.append(self.sensor_display)
        self.widget_children.append(self.main_tab)
        self.widget_children.append(self.feedback_settings_tab)
        self.widget_children.append(self.vision_stim_tab)
        self.widget_children.append(self.vision_override_tab)
        
        # Tabbed Group
        self.tabs = QTabWidget()
        self.tabs.addTab(self.main_tab, "Main")
        self.tabs.addTab(self.feedback_settings_tab, "Feedback Settings")
        self.tabs.addTab(self.vision_stim_tab, "Vision Stim")
        self.tabs.addTab(self.vision_override_tab, "Vision Override")

        # widget layout
        central_layout = QGridLayout()
        central_layout.setAlignment(Qt.AlignTop)
        central_layout.addWidget(self.sensor_display, 0, 0, 1, 1)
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