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
from groups.vision_feedback_visualization import VisionFeedbackVisualization


class SensorWindow(WidgetBase, QWidget):

    def __init__(self, parent, debug_checkbox_callback=None):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.debug_checkbox_callback = debug_checkbox_callback

        self.build_widget()


    def build_widget(self):

        # controls
        self.show_debug_window_checkbox = QCheckBox("Show Debug Window")
        self.show_debug_window_checkbox.clicked.connect(self.show_debug_checkbox_clicked)
        self.show_debug_window_checkbox.setChecked(False)
        self.show_debug_window_checkbox.setEnabled(False)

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
        
        # vision feedback
        self.vision_feedback_visualization = VisionFeedbackVisualization(self)
        self.vision_feedback_img = None
        self.vision_feedback_qimg = None
        self.vision_feedback_qpixmap = None
        
        # haptic monitor
        self.haptic_monitor = HapticMonitor(self)

        # layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.show_debug_window_checkbox, 0,0,1,2)
        main_layout.addWidget(self.sensor_group, 1,0,1,2, Qt.AlignCenter)
        main_layout.addWidget(self.vision_feedback_visualization, 2,0,1,1, )
        main_layout.addWidget(self.haptic_monitor, 2,1,1,1)
        self.setLayout(main_layout)
        self.show()


    def closeEvent(self, event):
        print('Closing Qt App')
        sys.exit(0)


    def show_debug_checkbox_clicked(self):
        if self.debug_checkbox_callback:
            # call external callback for debug checkbox
            self.debug_checkbox_callback(self.show_debug_window_checkbox.isChecked())

    def clear_show_debug_checkbox(self):
        self.show_debug_window_checkbox.setChecked(False)


    def set_tactor_functional_indexes(self, tactor_functional_indexes):
        self.haptic_monitor.set_tactor_functional_indexes(tactor_functional_indexes)

    def set_vision_feedback_image(self, qImg: QImage):
        self.vision_feedback_visualization.setImg(qImg)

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


    def get_debug_window_enabled(self):
        return self.show_debug_window_checkbox.isChecked()     


# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = SensorWindow(None)
#     core_window.update()
#     core_window.show()
#     App.exec()