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


    def build_widget(self):

        # sensor group
        #  rgb image
        self.rgb_img_label = QLabel("RGB")
        self.rgb_img = None
        self.rgb_qimg = None
        self.rgb_qpixmap = None
        
        #  depth image
        self.depth_img_label = QLabel("Depth")
        self.depth_img = None
        self.depth_qimg = None
        self.depth_qpixmap = None
        #  semantic image
        self.semantic_img_label = QLabel("Semantic")        
        self.semantic_img = None
        self.semantic_qimg = None
        self.semantic_qpixmap = None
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
        main_layout.addWidget(self.sensor_group, 0,0,1,2)
        main_layout.addWidget(self.visual_feedback_visualization, 1,0,1,1)
        main_layout.addWidget(self.haptic_monitor, 1,1,1,1)
        self.setLayout(main_layout)
        
        # main_layout = QVBoxLayout()
        # main_layout.addWidget(self.sensor_group)
        # main_layout.addWidget(self.visual_feedback_visualization)
        # self.setLayout(main_layout)

        # # If inheriting from QMainWindow:
        # self.main_group = QGroupBox()
        # self.main_group.setLayout(main_layout)        
        # self.setCentralWidget(self.main_group)

        self.show()

    def closeEvent(self, event):
        print('Closing Qt App')
        sys.exit(0)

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
        self.haptic_monitor.set_actuator_states(actuator_states)


# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = SensorWindow(None)
#     core_window.update()
#     core_window.show()
#     App.exec()