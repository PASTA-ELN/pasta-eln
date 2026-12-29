.. _gui:

Using the PASTA-ELN GUI
=======================

.. raw:: html

   <div class="three-columns">
      <a href="index.html" class="back-button"><b>&larr; Back</b></a>
      <div style="flex: 12;">
         <h2>Using the PASTA-ELN GUI</h2>
      </div>
   </div>

PASTA-ELN is organized around the currently selected project. The main window
contains four areas:

* **Projects**: Select a project, create a project with **+**, or show hidden
  projects.
* **Home**: Browse the selected project's folder and item hierarchy.
* **Common Lists**: Open lists of measurements, samples, workflows, devices,
  tags, and unidentified items. Available item types may depend on the project
  group configuration.
* **Details**: View or edit the selected item. Select an item again to close
  the details pane.

Common actions
--------------

The following table gives the shortest route to the most common tasks.

.. csv-table::
   :widths: 35, 65
   :header-rows: 1

   Goal,Where to find it
   Add a project,Click **+** in the Projects area
   Add a folder,Use **Add child folder** or the project-tree context menu
   Add an item,Use the project-tree context menu: **Add item**
   Add files,Use **Project > Add files…** or drag files onto a folder
   Scan files,Use **More > Scan project** or **Scan folder** in the project-tree context menu
   Edit metadata,Select an item and click **Edit** in the Details pane
   Configure item types,Use **Project group > Configure > Item type editor**
   Configure definitions,Use **Project group > Configure > Definitions editor**
   Publish a project,Use **Project > Upload project to repository**

Project visibility and files
----------------------------

The **View** menu in the project view controls whether hidden items and
project details are shown, and whether the hierarchy is displayed compactly or
in full. The **More** menu also contains project editing and project-specific
add-ons.

Files can be imported directly into a selected folder by drag-and-drop. The
**More > Scan project** action checks the project directory for files and folders that
are not yet represented in the database and runs applicable extractors.
To scan only one folder and its subfolders, right-click it in the project tree
and select **Scan folder**.

To show additional interface controls, open **Other > Configuration > Interface**
and set **Interface detail level** to **Advanced**. The default level keeps
less commonly used controls hidden.

Important and advanced actions
------------------------------

Some operations affect stored data or external services:

* **Project > Remove current project…** permanently removes the project from the
  database and should be used only after checking the project selection.
* **Project group > Synchronize** exchanges data with a configured ElabFTW
  server. The available upload/download actions depend on the installation.
* **Other > Configuration > Repository** stores and verifies Zenodo or Dataverse
  connection details. The upload dialog allows the metadata and item types to
  be reviewed before uploading.

For table-specific operations such as filtering, CSV export, sequential editing,
or rerunning extractors, use the **Actions**, **View**, and **More** menus above
the relevant list. These controls are intentionally kept close to the list
because they apply only to that item type. Links to other items show the name
of the linked item, e.g. ``☍ Microscope A``: filter for this name to find all
items linked to it. Links whose target no longer exists show ``oo``.

A filter keeps rows whose cell contains the filter text. Filter text such as
``>= 15`` or ``< 2000`` compares the leading number of each cell instead, so
``< 2000`` also finds dates before the year 2000; combine two filters for a
range. The invert button next to a filter keeps the non-matching rows.

Skipping folders during scans
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Advanced users can prevent a folder and its contents from being processed by
the project scanner. Select the folder, open **Details > Actions**, and select
**Exclude folder from scans**. PASTA-ELN creates a marker file named
``.pastaELN_ignore`` in that folder. The marker affects future scans only.
The title in the Details pane shows ⊘ while the folder is excluded.
Entries already present in the database
are retained while the folder is excluded.

Configuration
-------------

Open **Other > Configuration** to change the following:

* **Project group**: local data paths, add-on paths, common folders, and
  optional ElabFTW settings.
* **Interface**: color style, interface detail level, image size and item height,
  logging, upload, and extractor limits. The **Advanced** detail level reveals less commonly used interface and configuration options.
* **Author**: author and organization information used in metadata.
* **Repository**: Zenodo and Dataverse server addresses, API keys, and sub-dataverse.
* **Add-on parameters**: settings required by installed add-ons.

**Save** stores the changes of all tabs, **Cancel** discards them. Entries with a
**Verify** button can only be saved after they were verified successfully. To
remove a server, empty its address and API key.

**Other > Developer tools > Setup** offers installation repair, shortcut creation,
and example data.

The **Item type editor** and **Definitions editor** are intended for users who
maintain a project group's data structure. Changes to these settings affect
forms and list columns for subsequent use. The item type editor exports and
imports item types as ELN files without items; the import previews the
differences before it changes anything.
