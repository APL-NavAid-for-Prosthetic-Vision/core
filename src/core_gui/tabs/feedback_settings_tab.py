# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# custom modules
from widget_base import WidgetBase
from groups.feedback_settings import FeedbackSettingsGroup


class FeedbackSettingsTab(WidgetBase, QWidget): 

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        self.gui_window = parent

        # WidgetBase
        self.build_widget()


    def build_widget(self):

        # child widgets
        self.feedback_settings_group = FeedbackSettingsGroup(self) 

        # WidgetBase
        self.widget_children.append(self.feedback_settings_group)

        # tab layout
        layout = QGridLayout()
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(self.feedback_settings_group, 0, 0, 1, 1)
        self.setLayout(layout)
