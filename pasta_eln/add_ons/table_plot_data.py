"""example add-on: plot data from files

THIS IS A VERY ADVANCED ADD-ON TUTORIAL
This tutorial teaches
- how to plot the data from files
"""
# This tutorial follows the conventional four-space indentation style
# pylint: disable=bad-indentation
import matplotlib
import pandas as pd
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)
from pasta_eln.addons import MplCanvas, callDataExtractor, isFloat

# The following two variables are mandatory
description  = 'Analyze data'  # short description shown in the menu
reqParameter = {} #possibility for required parameters: like API-key, etc. {'API': 'text'}


class DataAnalyse(QDialog):
  """ Editor to change metadata of binary file """
  def __init__(self, df, data, widget):
    """
    Initialization

    Args:
      data (list): all data
      widget (Any): host widget for the action or dialog
      df (Any): dataframe to display
    """
    super().__init__()
    self.df = df
    self.data = data
        # GUI elements
    self.setWindowTitle('Analyze data')
    self.setMinimumWidth(1050)  #set size to match 4 blocks of 8bytes
    masterL = QHBoxLayout(self)
    masterL.setSpacing(4)
    self.setStyleSheet(f"QLineEdit, QComboBox {{  {widget.comm.palette.get('secondaryText','color')} }}")
    mainW = QWidget(self)
    mainL = QVBoxLayout(mainW)
    mainL.setSpacing(5)
    mainL.setContentsMargins(0, 0, 0, 0)
    masterL.addWidget(mainW)
    self.rightW = QTableWidget(self.df.shape[0], 1)
    for row in range(self.rightW.rowCount()):
      item = QTableWidgetItem(self.df['name'].iloc[row])
      item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
      item.setCheckState(Qt.CheckState.Checked)
      self.rightW.setItem(row, 0, item)
    self.rightW.setStyleSheet('QTableView::indicator {width: 24px; height: 24px;}')
    self.rightW.verticalHeader().hide()
    self.rightW.horizontalHeader().hide()
    self.rightW.clicked.connect(self.cellClicked)
    self.rightW.setAlternatingRowColors(True)
    header = self.rightW.horizontalHeader()
    header.setStyleSheet('QHeaderView::section {padding: 0px 5px; margin: 0px;}')
    header.setStretchLastSection(True)
    masterL.addWidget(self.rightW)
    self.columns = list(data[0].columns)

    #graph
    self.graphW = QWidget(self)
    graphL = QVBoxLayout(self.graphW)
    graphL.setSpacing(0)
    graphL.setContentsMargins(0, 0, 0, 0)
    self.graph = MplCanvas(width=5, height=4, dpi=100)
    self.graphToolbar = NavigationToolbar(self.graph, self)
    self.graphToolbar.setIconSize(QSize(24, 24))
    self.graphToolbar.setStyleSheet('QToolButton {min-width: 18px; min-height: 24px;}')
    graphL.addWidget(self.graphToolbar)
    graphL.addWidget(self.graph)
    mainL.addWidget(self.graphW, stretch=1)

    #X-Axis
    rowXL = QHBoxLayout()
    rowXL.setSpacing(10)
    rowXL.setContentsMargins(5, 5, 0, 5)
    mainL.addLayout(rowXL)
    xAxisTitle = QLabel('X-axis:')
    xAxisTitle.setStyleSheet('border: none; font-size: 14pt;')
    rowXL.addWidget(xAxisTitle)
    self.xAxisCB = QComboBox()
    self.xAxisCB.addItems(self.columns)
    self.xAxisCB.currentTextChanged.connect(self.refresh)
    rowXL.addWidget(self.xAxisCB)
    rowXL.addWidget(QLabel('Minimum:'))
    self.xAxisMin = QLineEdit('')
    self.xAxisMin.textChanged.connect(self.refresh)
    rowXL.addWidget(self.xAxisMin)
    rowXL.addWidget(QLabel('Maximum:'))
    self.xAxisMax = QLineEdit('')
    self.xAxisMax.textChanged.connect(self.refresh)
    rowXL.addWidget(self.xAxisMax)
    rowXL.addWidget(QLabel('Label:'))
    self.xAxisLabel = QLineEdit('')
    self.xAxisLabel.textChanged.connect(self.refresh)
    rowXL.addWidget(self.xAxisLabel)

    #Y-Axis
    self.rowYW = QWidget(self)
    rowYL = QHBoxLayout(self.rowYW)
    rowYL.setSpacing(10)
    rowYL.setContentsMargins(5, 5, 0, 5)
    mainL.addWidget(self.rowYW)
    yAxisTitle = QLabel('Y-axis:')
    yAxisTitle.setStyleSheet('border: none; font-size: 14pt;')
    rowYL.addWidget(yAxisTitle)
    self.yAxisCB = QComboBox()
    self.yAxisCB.addItems(self.columns)
    self.yAxisCB.currentTextChanged.connect(self.refresh)
    rowYL.addWidget(self.yAxisCB)
    rowYL.addWidget(QLabel('Minimum:'))
    self.yAxisMin = QLineEdit('')
    self.yAxisMin.textChanged.connect(self.refresh)
    rowYL.addWidget(self.yAxisMin)
    rowYL.addWidget(QLabel('Maximum:'))
    self.yAxisMax = QLineEdit('')
    self.yAxisMax.textChanged.connect(self.refresh)
    rowYL.addWidget(self.yAxisMax)
    rowYL.addWidget(QLabel('Label:'))
    self.yAxisLabel = QLineEdit('')
    self.yAxisLabel.textChanged.connect(self.refresh)
    rowYL.addWidget(self.yAxisLabel)

    footer = QHBoxLayout()
    footer.addStretch()
    self.closeButton = QPushButton('Close')
    self.closeButton.setDefault(True)
    self.closeButton.clicked.connect(self.reject)
    footer.addWidget(self.closeButton)
    mainL.addLayout(footer)

    self.refresh()

  def refresh(self):
    """Refresh the plot from the selected data"""
    matplotlib.pyplot.close('all')
    self.graph.axes.cla()
    for idx, iData in enumerate(self.data):
      item = self.rightW.item(idx, 0)
      if item.checkState() != Qt.CheckState.Checked:
        continue
      x = iData[self.xAxisCB.currentText()]
      y = iData[self.yAxisCB.currentText()]
      label = list(self.df['name'])[idx]
      self.graph.axes.plot(x, y, label=label)
    self.graph.axes.legend()
    xMin = None if self.xAxisMin.text()=='' or not isFloat(self.xAxisMin.text()) else float(self.xAxisMin.text())
    xMax = None if self.xAxisMax.text()=='' or not isFloat(self.xAxisMax.text()) else float(self.xAxisMax.text())
    yMin = None if self.yAxisMin.text()=='' or not isFloat(self.yAxisMin.text()) else float(self.yAxisMin.text())
    yMax = None if self.yAxisMax.text()=='' or not isFloat(self.yAxisMax.text()) else float(self.yAxisMax.text())
    self.graph.axes.set_xlabel(self.xAxisLabel.text() or self.xAxisCB.currentText())
    self.graph.axes.set_ylabel(self.yAxisLabel.text() or self.yAxisCB.currentText())
    self.graph.axes.set_xlim(left=xMin, right=xMax)
    self.graph.axes.set_ylim(bottom=yMin, top=yMax)
    self.graph.axes.tick_params(axis='both', direction='in')
    self.graph.draw() # Trigger the canvas to update and redraw


  def cellClicked(self, item):
    """ after table is clicked: refresh graph
      Args:
        item (Any): layout or model item being handled
    """
    self.refresh()


def main(comm, df, widget, parameter={}):
    """ main function: has to exist and is called by the menu
    Args:
        comm (communication): Shared communication object
        df (Dataframe): dataframe with the data to plot. The docIDand path columns are of most interest
        widget (QWidget): allows to create new gui dialogs
        parameter (dict): ability to pass parameters

    Returns:
        bool: success
    """
    # no cleaning needed since we only use id and path columns
    rows, data = [], []                                 # only files with data, such that names and data match
    for _, row in df.iterrows():
        res = callDataExtractor(row['docID'], comm)
        if res is None:
            continue
        # Here you can process the extracted data further, e.g., plot it
        if isinstance(res, pd.DataFrame):
            rows.append(row)
            data.append(res)
        else:
            print(f"Extracted data is not a DataFrame. {row['path']}")
    if data:
        dataAnalyse = DataAnalyse(pd.DataFrame(rows), data, widget)
        dataAnalyse.exec()
    return True
