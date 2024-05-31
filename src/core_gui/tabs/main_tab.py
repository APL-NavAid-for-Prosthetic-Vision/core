# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from widget_base import WidgetBase
from groups.landmark_control import LandmarkControl
from groups.nav_control import NavControl
from groups.waypoint_selector import WaypointSelector
from groups.map_control import MapControl
from groups.audio_reannounce import AudioReannounce
from groups.rosbag_control import RosbagControl
from groups.executive_control import ExecutiveControl


class MainTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent
        self.build_widget()


    def build_widget(self):

        # child widgets
        self.executive_control = ExecutiveControl(self)
        self.audio_reannounce = AudioReannounce(self)
        self.map_control = MapControl(self)
        self.landmark_control = LandmarkControl(self)
        self.rosbag_control = RosbagControl(self)
        self.nav_control = NavControl(self)
        self.waypoint_selector = WaypointSelector(self)

        # WidgetBase
        self.widget_children.append(self.executive_control)
        self.widget_children.append(self.audio_reannounce)
        self.widget_children.append(self.map_control)
        self.widget_children.append(self.landmark_control)
        self.widget_children.append(self.rosbag_control)
        self.widget_children.append(self.nav_control)
        self.widget_children.append(self.waypoint_selector)
        
        # tab layout
        layout_col1 = QVBoxLayout()
        layout_col1.setAlignment(Qt.AlignTop)
        layout_col1.addWidget(self.executive_control)
        layout_col1.addWidget(self.audio_reannounce)
        layout_col1.addWidget(self.map_control)
        layout_col1.addWidget(self.landmark_control)
        group_col1 = QGroupBox()
        group_col1.setLayout(layout_col1)

        layout_col2 = QVBoxLayout()
        layout_col2.setAlignment(Qt.AlignTop)
        layout_col2.addWidget(self.rosbag_control)
        layout_col2.addWidget(self.nav_control)
        layout_col2.addWidget(self.waypoint_selector)
        group_col2 = QGroupBox()
        group_col2.setLayout(layout_col2)

        layout = QGridLayout()
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(group_col1,        0, 1, 1, 1)
        layout.addWidget(group_col2,        0, 2, 1, 1)

        # layout = QGridLayout()
        # layout.setAlignment(Qt.AlignTop)
        # layout.addWidget(self.map_control,             0, 0, 1, 1)
        # layout.addWidget(self.landmark_control,        1, 0, 2, 1)
        # layout.addWidget(self.nav_control,             0, 1, 2, 1)
        # layout.addWidget(self.waypoint_selector,       2, 1, 1, 1)
        
        #layout.setRowStretch(1, 1) # expand row to fill available vertical space

        self.setLayout(layout)