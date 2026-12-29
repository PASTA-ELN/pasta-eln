.. _definitions:

Definitions and Data Hierarchy
==============================

.. raw:: html

   <div class="three-columns">
      <a href="index.html" class="back-button" style="flex: 1; height: 25px;"><b>&larr; Back</b></a>
      <div style="flex: 12;">
         <h2>Define Item Types and Definitions</h2>
      </div>
   </div>

**Overview**: Define item types and their properties in the :ref:`Item type editor <dataSchemeEditor>`. Specify terms and URLs to relate to ontologies in the :ref:`Definitions editor <definitionGUI>`.

.. _dataSchemeEditor:

Item type editor
----------------

**Project group > Configure > Item type editor** allows users to:

1. Select, edit, or create item types.
2. Specify the properties of an item type in a table, including:
   - **Description**
   - **Unit**
   - **Mandatory status**
   - **Item list**: Link to items of another item type (e.g., procedures).
   - **Free list**: Offer fixed values (e.g., "Oven", "Fume hood").

**Note**: Property names must be unique within a tab. The **default** tab includes name, tags, and comment.

.. _definitionGUI:

Definitions editor
------------------

Open it with **Project group > Configure > Definitions editor**.

Scientific properties require detailed definitions. For example:

.. code-block::

    temperature_A : 97

Here, **temperature_A** is the **key**, and 97 is the **value**. However, additional details like:

- **Scientific unit**
- **Description**
- **PURL/IRI**

are essential. A complete representation:

.. code-block::

    temperature_A : {
        'value': 97,
        'unit': 'C',
        'description': 'Temperature inside the instrument’s right side',
        'PURL': 'https://www.wikidata.org/wiki/Q11466'}

Additional metadata can include:

- **Uncertainty**: Margin of error.
- **Data type**: Integer, text, date, etc.
- **Allowable values**: E.g., temperatures cannot be below 0 K.

PASTA-ELN balances usability and flexibility, allowing most metadata in the **value** or **description** fields.

Handling Multiple Datasets and Item Types
-----------------------------------------

To avoid duplication, PASTA-ELN stores **description** and **PURL** for each **key** in a centralized table (*definitions*). The **value** and **unit** can be stored independently or inherit from the master definition. If both individual and master definitions specify a unit, the individual value's unit takes precedence.

This ensures each **key** is unique. For example:

- "Height" defined for instruments applies to samples, sharing the same **description** and **PURL** but potentially differing in units.
- Unique **keys** are required for distinct descriptions.

.. raw:: html

   <a href="index.html" class="back-button" style="flex: 1; height: 25px;"><b>&larr; Back</b></a>
   <span style="float: right"><img src="_static/pasta_logo.svg" alt="logo" style="width: 60px;"/></span>
