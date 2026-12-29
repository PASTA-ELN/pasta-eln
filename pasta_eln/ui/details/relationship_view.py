"""Qt relationship graph used by the Details pane"""
from __future__ import annotations
import math
from collections import deque
from typing import Any
from PySide6.QtCore import QPointF, Qt, Slot
from PySide6.QtGui import QColor, QPalette, QPen, QResizeEvent
from PySide6.QtWidgets import (QCheckBox, QGraphicsLineItem, QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView,
                               QGridLayout, QLabel, QSpinBox, QVBoxLayout, QWidget)
from pasta_eln.ui.details.context import DetailContext, DetailOrigin
from pasta_eln.ui.details.node_item import NodeItem
from pasta_eln.ui.gui_communicate import Communicate


class RelationshipView(QWidget):
  """Interactive, bounded relationship view for a selected document"""

  def __init__(self, comm: Communicate, parent: QWidget | None = None) -> None:
    """Create the relationship graph view
    Args:
      comm (Communicate): shared communication object
      parent (QWidget | None): parent widget
    """
    super().__init__(parent)
    self.comm = comm
    self.graph: dict[str, Any] = {'nodes': [], 'edges': []}
    self.rootID = ''
    self.scene = QGraphicsScene(self)
    self.view = QGraphicsView(self.scene)
    self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
    self.view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
    self.view.setMinimumHeight(400)
    self.depthSpinBox = QSpinBox()
    self.depthSpinBox.setRange(1, 10)
    self.depthSpinBox.setValue(2)
    self.depthSpinBox.setToolTip('Number of relationship levels shown from the selected item')
    self.neighboursSpinBox = QSpinBox()
    self.neighboursSpinBox.setRange(1, 500)
    self.neighboursSpinBox.setValue(50)
    self.neighboursSpinBox.setToolTip('Maximum neighbours considered for each node')
    self.showHierarchy = QCheckBox('Hierarchy')
    self.showHierarchy.setChecked(True)
    self.showLinks = QCheckBox('Links')
    self.showLinks.setChecked(True)
    self.comm.backendThread.worker.beSendRelationships.connect(self.onGetRelationships)
    controls = QGridLayout()
    controls.setContentsMargins(0, 0, 0, 0)
    controls.addWidget(QLabel('Levels from selected item'), 0, 0)
    controls.addWidget(self.depthSpinBox, 0, 1)
    controls.addWidget(QLabel('Neighbours per node'), 1, 0)
    controls.addWidget(self.neighboursSpinBox, 1, 1)
    controls.addWidget(self.showHierarchy, 2, 0)
    controls.addWidget(self.showLinks, 2, 1)
    layout = QVBoxLayout(self)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addLayout(controls)
    layout.addWidget(self.view)
    # Signals -> always paint
    self.depthSpinBox.valueChanged.connect(self.paint)
    self.neighboursSpinBox.valueChanged.connect(self.paint)
    self.showHierarchy.toggled.connect(self.paint)
    self.showLinks.toggled.connect(self.paint)

  def resizeEvent(self, event: QResizeEvent) -> None:
    """Fit the graph into the view whenever its size changes
      Args:
        event (QResizeEvent): resize event
    """
    super().resizeEvent(event)
    self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

  def setRootID(self, rootID: str) -> None:
    """Set the document around which the relationship graph is rendered
      Args:
        rootID (str): root document identifier
    """
    self.rootID = rootID
    self.paint()

  @Slot(dict)
  def onGetRelationships(self, graph: dict[str, Any]) -> None:
    """Store backend relationship data and render it for the selected document
      Args:
        graph (dict[str, Any]): relationship graph to render
    """
    if self.rootID:
      self.graph = graph
      self.paint()

  @Slot(str)
  def onNodeClicked(self, docID: str) -> None:
    """Open the item of a node in Details, as links in Details do; the graph then shows its relationships
      Args:
        docID (str): document identifier
    """
    self.comm.changeDetails.emit(DetailContext(docID, origin=DetailOrigin.LINK))

  def paint(self) -> None:
    """Render the selected neighbourhood using a compact radial layout"""
    self.scene.clear()
    if not self.rootID:
      return
    nodes = {node['id']: node for node in self.graph.get('nodes', [])}
    if self.rootID not in nodes:
      return
    edgeKinds = {'hierarchy', 'link'} if self.showLinks.isChecked() else {'hierarchy'}
    if not self.showHierarchy.isChecked():
      edgeKinds.discard('hierarchy')
    adjacency: dict[str, dict[str, None]] = {docID: {} for docID in nodes}  # ordered set of unique neighbours
    edges = [edge for edge in self.graph.get('edges', []) if edge['kind'] in edgeKinds]
    for edge in edges:
      if edge['source'] in adjacency and edge['target'] in adjacency:
        adjacency[edge['source']][edge['target']] = None
        adjacency[edge['target']][edge['source']] = None
    limit = self.neighboursSpinBox.value()
    distances = {self.rootID: 0}
    parents: dict[str, str] = {}
    queue = deque([self.rootID])
    while queue:
      current = queue.popleft()
      if distances[current] >= self.depthSpinBox.value():
        continue
      for neighbour in list(adjacency[current])[:limit]:
        if neighbour not in distances:
          distances[neighbour] = distances[current] + 1
          parents[neighbour] = current
          queue.append(neighbour)
    visible = set(distances)
    positions: dict[str, QPointF] = {self.rootID: QPointF(0, 0)}
    angles = {self.rootID: 0.0}
    for level in range(1, self.depthSpinBox.value() + 1):
      levelNodes = sorted((docID for docID in visible if distances[docID] == level),
                          key=lambda docID: (angles[parents[docID]], docID))   # children next to their parent
      if not levelNodes:
        break
      shift = (len(levelNodes) / sum(distances[docID] == level - 1 for docID in visible) - 1) / 2#centre group
      for index, docID in enumerate(levelNodes):
        angles[docID] = 2 * math.pi * (index - shift) / len(levelNodes) % (2 * math.pi)
        positions[docID] = QPointF(140 * level * math.cos(angles[docID]), 140 * level * math.sin(angles[docID]))
    for edge in edges:
      if edge['source'] in visible and edge['target'] in visible:
        line = QGraphicsLineItem(positions[edge['source']].x(), positions[edge['source']].y(),
                                 positions[edge['target']].x(), positions[edge['target']].y())
        line.setPen(QPen(QColor('#8a8a8a' if edge['kind'] == 'hierarchy' else '#4d8dcc'), 1.5))
        self.scene.addItem(line)
    for docID, position in positions.items():
      item = NodeItem(docID, QColor('#d8b365' if docID == self.rootID else '#82b7d9'))
      item.setToolTip(nodes[docID]['name'])
      # queued: the graph, incl. this node, is cleared only after the node has handled the click
      item.clicked.connect(self.onNodeClicked, type=Qt.ConnectionType.QueuedConnection)
      item.setPos(position)
      self.scene.addItem(item)
      label = QGraphicsSimpleTextItem(str(nodes[docID]['name'])[:28], item)
      label.setBrush(self.palette().color(QPalette.ColorRole.Text))
      label.setPos(-label.boundingRect().width() / 2, 27)
    self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-40, -40, 40, 40))
    self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
