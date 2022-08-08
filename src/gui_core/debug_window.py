from enum import Enum

# pyqt modules
from curses.ascii import LF
from pickle import NONE
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from core.srv import GUISettingsRequest
from widget_base import WidgetBase
from groups.haptic_monitor import HapticMonitor
from groups.visual_feedback_visualization import VisualFeedbackVisualization



class DebugWindow(WidgetBase, QWidget):

    def __init__(self, widget_parent, close_event_callback=None):
        
        WidgetBase.__init__(self, widget_parent)
        QWidget.__init__(self)

        self.close_event_callback = close_event_callback
        self.build_widget()


    def build_widget(self):

        # common output
        
        # debug max depth spinbox
        self.debug_max_depth_label = QLabel("Debug Max Depth (m)")
        self.debug_max_depth_dspinbox = QDoubleSpinBox()
        # don't emit change signals while typing (i.e., wait for "enter" or focus change)
        self.debug_max_depth_dspinbox.setKeyboardTracking(False)
        #self.debug_max_depth_dspinbox.valueChanged.connect(self.debug_max_depth_changed)
        self.debug_max_depth_dspinbox.setRange(1., 20.)
        self.debug_max_depth_dspinbox.setSingleStep(0.1)
        self.debug_max_depth_dspinbox.setValue(10.)

        # debug depth image
        self.debug_depth_img_label = QLabel("Debug Depth Image")
        self.debug_depth_qimg = None

        # mode-dependent output
        self.debug_stackedWidgetDict = {
            'Argus': QWidget(),
            'Obstacle': QWidget(),
            'Landmark': QWidget(),
            'Depth': QWidget(),
            'Passthrough': QWidget()
        }
        # must match the order in which widgets are added to stacked widget
        self.debug_stackedWidgetIndexDict = { 
            'Argus': 0,
            'Obstacle': 1,
            'Landmark': 2,
            'Depth': 3,
            'Passthrough': 4
        }        
        self.debug_stackedWidget = QStackedWidget()
        self.debug_stackedWidget.addWidget(self.debug_stackedWidgetDict['Argus'])
        self.debug_stackedWidget.addWidget(self.debug_stackedWidgetDict['Obstacle'])
        self.debug_stackedWidget.addWidget(self.debug_stackedWidgetDict['Landmark'])
        self.debug_stackedWidget.addWidget(self.debug_stackedWidgetDict['Depth'])
        self.debug_stackedWidget.addWidget(self.debug_stackedWidgetDict['Passthrough'])
        self.debug_stackedWidget.setCurrentIndex(self.debug_stackedWidgetIndexDict['Argus'])

        # Obstacle mode
        # debug obstacle image
        self.debug_obstacle_qimg1 = None
        self.debug_obstacle_img1_label = QLabel("Debug Obstacle Image 1")
        layout = QVBoxLayout()
        layout.addWidget(self.debug_obstacle_img1_label)
        self.debug_stackedWidgetDict['Obstacle'].setLayout(layout)

        # layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.debug_max_depth_label, 0,0,1,1)
        main_layout.addWidget(self.debug_max_depth_dspinbox, 0,1,1,1)
        main_layout.addWidget(self.debug_depth_img_label, 1,0,1,2)
        main_layout.addWidget(self.debug_stackedWidget, 2,0,1,2)
        self.setLayout(main_layout)


    def closeEvent(self, event):

        self.hide()
        if self.close_event_callback:
            self.close_event_callback()
        # stop propagation of event
        event.accept()


    def set_debug_depth_image(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        self.debug_depth_qimg = qImg.copy()
        self.debug_depth_img_label.setPixmap(QPixmap.fromImage(self.debug_depth_qimg))


    def set_debug_obstacle_image1(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        self.debug_obstacle_qimg1 = qImg.copy()
        self.debug_obstacle_img1_label.setPixmap(QPixmap.fromImage(self.debug_obstacle_qimg1))


    def get_debug_max_depth(self):
        return self.debug_max_depth_dspinbox.value()


    def get_debug_mode(self):
        """
        return  one of visual mode strings (e.g., Argus, Obstacle, etc.)
        """
        # get the dictionary index corresponding to the current mode index
        dict_index = list(self.debug_stackedWidgetIndexDict.values()).index(self.debug_stackedWidget.currentIndex())
        # return the dictionary key for the computed index
        return list(self.debug_stackedWidgetIndexDict.keys())[dict_index]


    def set_debug_mode(self, mode):
        """
        Params:
        mode    one of visual mode strings (e.g., Argus, Obstacle, etc.)
        """
        self.debug_stackedWidget.setCurrentIndex(self.debug_stackedWidgetIndexDict[mode])


    #--------------------
    # WidgetBase Methods
    #--------------------

    def set_state(self, settings: GUISettingsRequest):
        """
        Update GUI to match settings
        """
        # update child widgets
        WidgetBase.set_state(self, settings)

        # update self
        # set the debug window to match the visual feedback mode
        if settings.visual_mode != self.get_debug_mode():
            self.set_debug_mode(settings.visual_mode)
