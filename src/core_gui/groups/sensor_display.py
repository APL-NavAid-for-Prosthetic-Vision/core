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


class SensorDisplay(WidgetBase, QWidget):

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        # widget children
        self.vision_feedback_visualization = VisionFeedbackVisualization(self)
        self.haptic_monitor = HapticMonitor(self)
        self.widget_children.append(self.vision_feedback_visualization)
        self.widget_children.append(self.haptic_monitor)

        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # controls
        # show debug
        self.show_debug_images_checkbox = QCheckBox("Show Debug Images")
        self.show_debug_images_checkbox.clicked.connect(self.gui_state_changed)
        self.show_debug_images_checkbox.setChecked(False)
        #self.show_debug_images_checkbox.setEnabled(False)
        # max depth
        max_display_depth_label = QLabel("Max Display Depth (m)")
        self.max_display_depth_dspinbox = QDoubleSpinBox()
        self.max_display_depth_dspinbox.setKeyboardTracking(False) # don't emit change signals while typing (i.e., wait for "enter" or focus change)
        self.max_display_depth_dspinbox.valueChanged.connect(self.max_display_depth_changed)
        self.max_display_depth_dspinbox.setRange(1., 20.)
        self.max_display_depth_dspinbox.setSingleStep(0.1)
        self.max_display_depth_dspinbox.setValue(8.)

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
        sensor_layout = QGridLayout()
        sensor_layout.addWidget(self.rgb_img_label,         0,0,1,2)
        sensor_layout.addWidget(self.depth_img_label,       1,0,1,2)
        sensor_layout.addWidget(max_display_depth_label,    2,0,1,1)
        sensor_layout.addWidget(self.max_display_depth_dspinbox,     2,1,1,1)
        sensor_layout.addWidget(self.semantic_img_label,    3,0,1,2)
        # sensor_layout = QVBoxLayout()
        # sensor_layout.addWidget(self.rgb_img_label)
        # sensor_layout.addWidget(self.depth_img_label)
        # sensor_layout.addWidget(self.semantic_img_label)
        self.sensor_display = QGroupBox("Sensor Inputs")
        self.sensor_display.setLayout(sensor_layout)

        # layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.show_debug_images_checkbox, 0,0,1,2)
        main_layout.addWidget(self.sensor_display, 1,0,1,2, Qt.AlignCenter)
        main_layout.addWidget(self.vision_feedback_visualization, 2,0,1,1, )
        main_layout.addWidget(self.haptic_monitor, 2,1,1,1)
        self.setLayout(main_layout)

        self.widget_initialized = True


    def max_display_depth_changed(self):
        self.set_max_display_depth(self.max_display_depth_dspinbox.value())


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


    def rotateImage(self, qImg, rot_deg):
        """
        Return pixmap for rotated input image
        """
        pixmap = QPixmap.fromImage(self.qImg)
        tr = QTransform()
        tr.rotate(rot_deg)
        return pixmap.transformed(tr)


    def disable_debug_images(self):
        self.show_debug_images_checkbox.setChecked(False)
        self.gui_state_changed()


    def is_debug_images_enabled(self):
        return self.show_debug_images_checkbox.isChecked()


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()


    #---------------------
    # Widget Base Methods
    #---------------------

    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)

        # debug images enabled
        settings.debug_images_enabled = self.show_debug_images_checkbox.isChecked()

        return settings

# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = SensorDisplay(None)
#     core_window.update()
#     core_window.show()
#     App.exec()