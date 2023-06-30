# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import time
import threading

import rospy
from std_msgs.msg import Empty

# custom modules
from widget_base import WidgetBase


################################################################################
# Group for creating image frames
################################################################################
class SystemMonitor(WidgetBase, QGroupBox):
    
    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "System Monitor")

        self.widget_initialized = False
        self.heartbeat_period = 1

        self.mapping_is_online = False
        self.last_mapping_heartbeat_time = 0
        self.mapping_mutex = threading.Lock()

        self.path_planner_is_online = False
        self.last_path_planner_heartbeat_time = 0
        self.path_planner_mutex = threading.Lock()

        # Access to entire GUI
        self.gui = parent
        self.build_widget()

        ugv_name = rospy.get_param('/device_base/device_base_controller_node/ugv_name', 'device_base')
        path_planner_heartbeat_topic = '/' + ugv_name + '/controller_alive'

        rospy.logwarn(f'path_planner_heartbeat_topic: {path_planner_heartbeat_topic}')

        # ROS publishers
        # programmatically restarting path planner from GUI didn't work consistently and was abandoned
        #self.pub_restart_path_planner = rospy.Publisher('/core_gui/restart_path_planner', Empty, queue_size=1)

        # ROS subscribers
        rospy.Subscriber('/rtabmap/heartbeat', Empty, self.mapping_heartbeat_callback, queue_size=1)
        rospy.Subscriber(path_planner_heartbeat_topic, Empty, self.path_planner_heartbeat_callback, queue_size=1)

        # Timer callbacks
        status_timer = rospy.Timer(rospy.Duration(self.heartbeat_period), self.status_timer_callback)


    def build_widget(self):

        # self.style_online2 = \
        # "border: 2px solid; " + \
        # "border-radius: 20px; " + \
        # "border-style: outset; " + \
        # "background-color : green; "
        # "background: qradialgradient(cx: 0.3, cy: -0.4, fx: 0.3, fy: -0.4, radius: 1.35, stop: 0 #fff, stop: 1 #888)"
        self.style_online = "background-color : green"
        self.style_offline = "background-color : red"

        LED_size = 20
        rect = QRect(1,1,LED_size-2,LED_size-2)
        region = QRegion(rect, QRegion.Ellipse)

        # Mapping Online
        mapping_online_label = QLabel("Mapping Online")
        self.mapping_online_button = QPushButton()
        self.mapping_online_button.setFixedHeight(LED_size)
        self.mapping_online_button.setFixedWidth(LED_size)
        self.mapping_online_button.setMask(region)
        self.mapping_offline()
        # Path Planner Online
        path_planner_online_label = QLabel("Path Planner Online")
        self.path_planner_online_button = QPushButton()
        self.path_planner_online_button.setFixedHeight(LED_size)
        self.path_planner_online_button.setFixedWidth(LED_size)
        self.path_planner_online_button.setMask(region)
        self.path_planner_offline()

        # programmatically restarting path planner from GUI didn't work consistently and was abandoned
        # # Restart Path Planner Button
        # self.restart_path_planner_button = QPushButton("Restart Path Planner")
        # self.restart_path_planner_button.clicked.connect(self.restart_path_planner_button_callback)
        # self.restart_path_planner_button.setFixedWidth(200)
        # self.restart_path_planner_button.setStyleSheet("background-color : #ffc93c")

        # widget layout
        self.layout = QGridLayout()
        self.layout.setHorizontalSpacing(30)
        self.layout.addWidget(mapping_online_label,             0, 0, 1, 1)
        self.layout.addWidget(self.mapping_online_button,       0, 1, 1, 1)
        self.layout.addWidget(path_planner_online_label,        0, 2, 1, 1)
        self.layout.addWidget(self.path_planner_online_button,  0, 3, 1, 1)
        #self.layout.addWidget(self.restart_path_planner_button, 1, 2, 1, 1)
        self.setLayout(self.layout)


    def mapping_heartbeat_callback(self, msg: Empty):

        #rospy.logwarn("mapping heartbeat callback")

        self.mapping_mutex.acquire(blocking=True)
        self.last_mapping_heartbeat_time = time.time()
        self.mapping_mutex.release()


    def path_planner_heartbeat_callback(self, msg: Empty):

        #rospy.logwarn("path planner heartbeat callback")

        self.path_planner_mutex.acquire(blocking=True)
        self.last_path_planner_heartbeat_time = time.time()
        self.path_planner_mutex.release()


    def status_timer_callback(self, timer):

        # mapping status
        self.mapping_mutex.acquire(blocking=True)
        last_mapping_heartbeat = self.last_mapping_heartbeat_time
        self.mapping_mutex.release()

        if time.time() - last_mapping_heartbeat < self.heartbeat_period*2:
            if not self.mapping_is_online:
                self.mapping_online()
        elif self.mapping_is_online:
            self.mapping_offline()
        
        # path planner status
        self.path_planner_mutex.acquire(blocking=True)
        last_path_planner_heartbeat = self.last_path_planner_heartbeat_time
        self.path_planner_mutex.release()

        if time.time() - last_path_planner_heartbeat < self.heartbeat_period*2:
            if not self.path_planner_is_online:
                self.path_planner_online()
        elif self.path_planner_is_online:
            self.path_planner_offline()


    def mapping_offline(self):
        self.mapping_online_button.setStyleSheet(self.style_offline)
        self.mapping_is_online = False

    def mapping_online(self):
        self.mapping_online_button.setStyleSheet(self.style_online)
        self.mapping_is_online = True

    def path_planner_offline(self):
        self.path_planner_online_button.setStyleSheet(self.style_offline)
        self.path_planner_is_online = False

    def path_planner_online(self):
        self.path_planner_online_button.setStyleSheet(self.style_online)
        self.path_planner_is_online = True


    # programmatically restarting path planner from GUI didn't work consistently and was abandoned
    # def restart_path_planner_button_callback(self):
    #     self.pub_restart_path_planner.publish()
        