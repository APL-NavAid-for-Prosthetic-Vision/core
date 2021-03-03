from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
import sys 

app = QApplication(sys.argv)

window = QWidget()

mainLayout = QGridLayout()

group = QGroupBox("Grid")
window_layout = QVBoxLayout()

widget = QWidget()
widget.setGeometry(100,100,100,100)
widget.setFixedSize(500, 500)
layout = QGridLayout()
layout.setSpacing(0)  # No Spacing
layout.setContentsMargins(0, 0, 0, 0)
buttons = {}
for i in range(10):
    for j in range(10):
        # keep a reference to the buttons
        buttons[(i, j)] = QPushButton('')
        buttons[(i, j)].setMinimumSize(QSize(50, 50))
        buttons[(i, j)].setMaximumSize(QSize(50, 50))
        # add to the layout
        layout.addWidget(buttons[(i, j)], i, j)
widget.setLayout(layout)
widget.setGeometry(100,100,100,100)

window_layout.addWidget(widget)
group.setLayout(window_layout)
mainLayout.addWidget(group, 0, 0)
window.setLayout(mainLayout)


window.show()

sys.exit(app.exec_())