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
from widget_base import WidgetBase
from core.gui_core.groups.visual_feedback_visualization import VisualFeedbackVisualization


class SensorWindow(WidgetBase, QMainWindow):
    
    def __init__(self, node):
        
        WidgetBase.__init__(self, node)
        QMainWindow.__init__(self)

        self.gui_node = node
        
        self.build_widget()


    def build_widget(self):

        # sensor inputs
        # rgb image
        self.rgb_img_label = QLabel("RGB")
        # depth image
        self.depth_img_label = QLabel("Depth")
        # semantic image
        self.semantic_img_label = QLabel("Semantic")        
        sensor_layout = QVBoxLayout()
        sensor_layout.addWidget(self.rgb_img_label)
        sensor_layout.addWidget(self.depth_img_label)
        sensor_layout.addWidget(self.semantic_img_label)
        self.sensor_group = QGroupBox("Sensor Inputs")
        self.sensor_group.setLayout(sensor_layout)

        # visual feedback
        self.visual_feedback_visualization = VisualFeedbackVisualization(self)

        # widget layout
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.sensor_group)
        main_layout.addWidget(self.visual_feedback_visualization)        
        self.main_group = QGroupBox()
        self.main_group.setLayout(main_layout)

        self.setCentralWidget(self.main_group)
        self.show()


    def set_rgb_pixmap(self, rgb_pixmap):
        self.rgb_img_label.setPixmap(rgb_pixmap)

    def set_depth_pixmap(self, depth_pixmap):
        self.depth_img_label.setPixmap(depth_pixmap)

    def set_semantic_pixmap(self, semantic_pixmap):
        self.semantic_img_label.setPixmap(semantic_pixmap)



# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = SensorWindow(None)
#     core_window.update()
#     core_window.show()
#     App.exec()