from enum import Enum

# pyqt modules
from curses.ascii import LF
from pickle import NONE
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from core.srv import *
from widget_base import WidgetBase
from groups.haptic_monitor import HapticMonitor
from groups.visual_feedback_visualization import VisualFeedbackVisualization


class SensorWindow(WidgetBase, QWidget):

    def __init__(self, node):
        
        WidgetBase.__init__(self, node)
        QWidget.__init__(self)

        self.build_widget()
        self.build_debug_widget()


    def build_widget(self):

        # controls
        self.show_debug_checkbox = QCheckBox("Show Debug Window")
        self.show_debug_checkbox.clicked.connect(self.show_debug_checkbox_clicked)
        self.show_debug_checkbox.setChecked(True)

        # sensor group
        #  rgb image
        self.rgb_img_label = QLabel("RGB")
        self.rgb_qimg = None
        #  depth image
        self.depth_img_label = QLabel("Depth")
        self.depth_qimg = None
        #  semantic image
        self.semantic_img_label = QLabel("Semantic")        
        self.semantic_qimg = None
        #  layout
        sensor_layout = QVBoxLayout()
        sensor_layout.addWidget(self.rgb_img_label)
        sensor_layout.addWidget(self.depth_img_label)
        sensor_layout.addWidget(self.semantic_img_label)
        self.sensor_group = QGroupBox("Sensor Inputs")
        self.sensor_group.setLayout(sensor_layout)
        
        # visual feedback
        self.visual_feedback_visualization = VisualFeedbackVisualization(self)
        self.visual_feedback_img = None
        self.visual_feedback_qimg = None
        self.visual_feedback_qpixmap = None
        
        # haptic monitor
        self.haptic_monitor = HapticMonitor(self)

        # layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.show_debug_checkbox, 0,0,1,2)
        main_layout.addWidget(self.sensor_group, 1,0,1,2)
        main_layout.addWidget(self.visual_feedback_visualization, 2,0,1,1)
        main_layout.addWidget(self.haptic_monitor, 2,1,1,1)
        self.setLayout(main_layout)
        self.show()


    def build_debug_widget(self):
        self.debug_window = QWidget()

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
        self.debug_depth_img_label = QLabel("Debug Depth")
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


        # Obstacle mode
        # debug obstacle image
        self.debug_obstacle_img_label = QLabel("Debug Obstacle")
        self.debug_obstacle_qimg = None
        layout = QVBoxLayout()
        layout.addWidget(self.debug_obstacle_img_label)
        self.debug_stackedWidgetDict['Obstacle'].setLayout(layout)

        # layout
        self.debug_layout = QGridLayout()
        self.debug_layout.addWidget(self.debug_max_depth_label, 0,0,1,1)
        self.debug_layout.addWidget(self.debug_max_depth_dspinbox, 0,1,1,1)
        self.debug_layout.addWidget(self.debug_depth_img_label, 1,0,1,2)
        self.debug_layout.addWidget(self.debug_stackedWidget, 2,0,1,2)


    def closeEvent(self, event):
        print('Closing Qt App')
        sys.exit(0)

    def set_tactor_functional_indexes(self, haptic_tactor_indexes):
        self.haptic_monitor.set_tactor_functional_indexes(haptic_tactor_indexes)

    def set_visual_feedback_image(self, qImg: QImage):
        self.visual_feedback_visualization.setImg(qImg)

    def set_rgb_image(self, qImg: QImage):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.rgb_qimg = qImg.copy()
        self.rgb_img_label.setPixmap(QPixmap.fromImage(self.rgb_qimg))

    def set_depth_image(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.depth_qimg = qImg.copy()
        self.depth_img_label.setPixmap(QPixmap.fromImage(self.depth_qimg))

    def set_semantic_image(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.semantic_qimg = qImg.copy()
        self.semantic_img_label.setPixmap(QPixmap.fromImage(self.semantic_qimg))

    def set_haptic_state(self, actuator_states):
        self.haptic_monitor.set_tactor_index_states(actuator_states)

    def set_debug_depth_image(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        if self.show_debug_checkbox.isChecked():
            self.debug_depth_qimg = qImg.copy()
            self.debug_depth_img_label.setPixmap(QPixmap.fromImage(self.debug_depth_qimg))

    def set_debug_obstacle_image(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        if self.show_debug_checkbox.isChecked():
            self.debug_obstacle_qimg = qImg.copy()
            self.debug_obstacle_img_label.setPixmap(QPixmap.fromImage(self.debug_obstacle_qimg))


    def show_debug_checkbox_clicked(self):
        if self.show_debug_checkbox.isChecked():
            self.debug_window.show()
        else:
            self.debug_window.hide()

    def get_debug_max_depth(self):
        return self.debug_max_depth_dspinbox.value()

    def set_debug_mode(self, mode):
        """
        Params:
        mode    one of visual mode strings (e.g., Argus, Obstacle, etc.)
        """



# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = SensorWindow(None)
#     core_window.update()
#     core_window.show()
#     App.exec()