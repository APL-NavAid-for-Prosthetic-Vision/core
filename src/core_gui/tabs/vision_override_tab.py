# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from widget_base import WidgetBase
from groups.vision_override import VisionOverride


################################################################################
# Main Core GUI
################################################################################

class VisionOverrideTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent
        self.build_widget()


    def build_widget(self):

        # child widgets
        #self.camera_view = CameraView(self)
        self.vision_override = VisionOverride(self)

        # WidgetBase
        self.widget_children.append(self.vision_override)

        # widget layout
        main_layout = QGridLayout()
        main_layout.setAlignment(Qt.AlignTop)
        main_layout.addWidget(self.vision_override, 0, 0, 1, 1)

        self.setLayout(main_layout)