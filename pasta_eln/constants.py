"""Application defaults, display text, and shared constants"""
from typing import Any

defaultDocTypes: list[list[str]] = [
  #docType,               PURL,                                              title,          icon,                   shortcut, view
  ['x0',                  'http://purl.obolibrary.org/obo/NCIT_C47885',      'Projects',     '',                     '',      'name,tags,.status,.objective,comment'],
  ['x1',                  'http://purl.obolibrary.org/obo/NCIT_C101129',     'Folders',      '',                      '',     ''],
  ['measurement',         'http://purl.obolibrary.org/obo/NCIT_C42790',      'Measurements', 'fa5s.thermometer-half', 'm',    'name,tags,comment,type,image,.sample,.workflow/procedure'],
  ['sample',              'http://purl.obolibrary.org/obo/NCIT_C19157',      'Samples',      'fa5s.vial',             's',    'name,tags,.chemistry,comment,qrCodes'],
  ['workflow',            'http://purl.obolibrary.org/obo/NCIT_C42753',      'Workflows',    'fa5s.list-ol',          'w',    'name,tags,comment'],
  ['workflow/procedure',  'https://schema.org/procedure',                    'Procedures',   '',                      '',     'name,tags,comment,content'],
  ['workflow/workplan' ,  'http://purl.obolibrary.org/obo/PROCO_0000093',    'Workplans',    '',                      '',     'name,tags,comment,content'],
  ['workflow/worklog'  ,  'http://dicom.nema.org/resources/ontology/DCM/LOG','Worklogs',    '',                      '',     'name,tags,comment,content'],
  ['device',              'http://purl.obolibrary.org/obo/NCIT_C16742',      'Devices',  'ri.scales-2-line',          'd',    'name,tags,comment,.vendor'],
  ['device/extension',    'https://www.wikidata.org/wiki/Q19841649',         'Extensions',   '',                      '',     'name,tags,comment,.vendor'],
]


defaultSchema: list[list[str|int]] = [
  #docType,            group,index,key,        unit, mandatory, list
  ['x0',                  '', 0,   'name',      '',   'T',       ''],
  ['x0',                  '', 1,   'tags',      '',   '',        ''],
  ['x0',                  '', 2,   'status',    '',   '',        'active,paused,passive,finished'],
  ['x0',                  '', 3,   'objective', '',   '',        ''],
  ['x0',                  '', 4,   'comment',   '',   '',        ''],
  ['x1',                  '', 0,   'name',      '',   'T',       ''],
  ['x1',                  '', 1,   'tags',      '',   '',        ''],
  ['x1',                  '', 2,   'comment',   '',   '',        ''],
  ['measurement',         '', 0,   'name',      '',   'T',       ''],
  ['measurement',         '', 1,   'tags',      '',   '',        ''],
  ['measurement',         '', 2,   'comment',   '',   '',        ''],
  ['measurement',         '', 3,   'sample',    '',   '',        'sample'],
  ['measurement',         '', 4,   'workflow/procedure','','','workflow/procedure'],
  ['measurement',         '', 5,   'device','',   '',        'device'],
  ['sample',              '', 0,   'name',      '',   'T',       ''],
  ['sample',              '', 1,   'tags',      '',   '',        ''],
  ['sample',              '', 2,   'chemistry', '',   '',        ''],
  ['sample',              '', 3,   'comment',   '',   '',        ''],
  ['sample',              '', 4,   'qrCodes',   '',   '',        ''],
  ['sample',      'geometry', 0,   'height',    'mm', '',        ''],
  ['sample',      'geometry', 1,   'width',     'mm', '',        ''],
  ['sample',      'geometry', 2,   'length',    'mm', '',        ''],
  ['workflow',            '', 0,   'name',      '',   'T',       ''],
  ['workflow',            '', 1,   'tags',      '',   '',        ''],
  ['workflow',            '', 2,   'comment',   '',   '',        ''],
  ['workflow',            '', 3,   'content',   '',   '',        ''],
  ['workflow/procedure',  '', 0,   'name',      '',   'T',       ''],
  ['workflow/procedure',  '', 1,   'tags',      '',   '',        ''],
  ['workflow/procedure',  '', 2,   'comment',   '',   '',        ''],
  ['workflow/procedure',  '', 3,   'content',   '',   '',        ''],
  ['workflow/workplan',   '', 0,   'name',      '',   'T',       ''],
  ['workflow/workplan',   '', 1,   'tags',      '',   '',        ''],
  ['workflow/workplan',   '', 2,   'comment',   '',   '',        ''],
  ['workflow/workplan',   '', 3,   'content',   '',   '',        ''],
  ['workflow/worklog',    '', 0,   'name',      '',   'T',       ''],
  ['workflow/worklog',    '', 1,   'tags',      '',   '',        ''],
  ['workflow/worklog',    '', 2,   'comment',   '',   '',        ''],
  ['workflow/worklog',    '', 3,   'content',   '',   '',        ''],
  ['device',              '', 0,   'name',      '',   'T',       ''],
  ['device',              '', 1,   'tags',      '',   '',        ''],
  ['device',              '', 2,   'comment',   '',   '',        ''],
  ['device',              '', 3,   'vendor',    '',   '',        ''],
  ['device/extension',    '', 0,   'name',      '',   'T',       ''],
  ['device/extension',    '', 1,   'tags',      '',   '',        ''],
  ['device/extension',    '', 2,   'comment',   '',   '',        ''],
  ['device/extension',    '', 3,   'vendor',    '',   '',        '']
]


defaultDefinitions = [
  ['name',               'What is the name of this item?',                                ''],
  ['tags',               'What are the tags?',                                             ''],
  ['.status',            'What is the project status?',                                    ''],
  ['.objective',         'What is the objective?',                                         ''],
  ['comment',            'What is the comment?',                                           ''],
  ['content',            'What is the procedure? Markdown is supported, and the content can be filled from a file.', ''],
  ['.vendor',            'Who is the vendor?',                                             ''],
  ['.sample',            'Which sample was used?',                                         ''],
  ['.workflow/procedure','Which procedure was used?',                                      ''],
  ['.chemistry',         'What is its chemical composition?',                              ''],
  ['qrCodes',            '',                           'https://www.wikidata.org/wiki/Q12203'],
  ['geometry.width',     'Sample width',                                                   ''],
  ['geometry.length',    'Sample length',                                                  ''],
  ['geometry.height',    'Sample height',                         'https://schema.org/height']
]


defaultDataHierarchyNode: list[dict[str, str]] = [
  {'docType':'-','class':'','idx':'0','name':'name',   'query':'What is the name?',     'unit':'','PURL':'','mandatory':'T','list':''},
  {'docType':'-','class':'','idx':'1','name':'tags',   'query':'What are the tags?',    'unit':'','PURL':'','mandatory':'','list':''},
  {'docType':'-','class':'','idx':'2','name':'comment','query':'What is the comment?','unit':'','PURL':'','mandatory':'','list':''}
  ]


defaultConfiguration: dict[str, Any] = {
  'defaultProjectGroup': 'research',
  'userID': '$os.getlogin()$',
  'version': 0,
  'qrPrinter': {},
  'authors': [{'first': '', 'last': '', 'title': '', 'email': '', 'orcid': '',
               'organizations': [{'organization': '', 'rorid': ''}]}],
  'GUI': {},
  'projectGroups': {},
  'signingKeyPair': {},
  'repositories': {},
  'addOnParameter': {}
}

defaultUIState: dict[str, Any] = {
  'showHiddenProjects': True,
  'showHiddenListItems': True,
  'showHiddenProjectTreeItems': True,
  'showDetailsAll': False,
  'showProjectDetails': True,
  'dockState': '',
}

defaultScanExcludePatterns = ['.*', 'trash_*', 'venv', 'env', '__pycache__', 'node_modules', 'dist', 'build',
  '.DS_Store', 'Thumbs.db']

# level 1: type of property
#   within each: array of 3: description, default, all_choices
configurationGUI: dict[str, Any] = {
  'general': {
    'showHidden': ['Show hidden items by default', 'Yes', ['Yes','No']],
    'autosave': ['Autosave items in form', 'No', ['Yes', 'No']],
    'checkForUpdates': ['Check for updates on startup', 'Yes', ['Yes', 'No']],
    'spellcheckLanguage': ['Spellcheck language', 'English (en)',
                           ['Deutsch (de)', 'English (en)', 'Español (es)', 'Français (fr)', 'Italiano (it)',
                            'Português (pt)', 'Русский (ru)', 'العربية (ar)', 'Euskara (eu)', 'Latviešu (lv)',
                            'Nederlands (nl)', 'فارسی (fa)']]
  },
  'appearance': {
    'theme': ['Color style', 'automatic', ['automatic', 'dark', 'light']],
    'detailsLevel': ['Interface detail level', 'Default', ['Default', 'Advanced']],
    'imageSizeDetails': ['Image size in form', 600, [300, 400, 500, 600]],
    'projectItemHeight': ['Project item height', 250, [200, 250, 300, 400]],
  },
  'advanced': {
    'loggingLevel': ['Logging level (more->less)', 'INFO', ['DEBUG', 'INFO', 'WARNING', 'ERROR']],
    'maxUploadSize': ['Maximum upload size', '100 MB', ['50 MB', '100 MB', '500 MB', '1 GB']],
    'maxExtractionDuration': ['Maximum duration of extractor', '1 min', ['10 sec', '1 min', '10 min']],
    'maxExtractionMetadataSize': ['Maximum metadata size for User and Vendor', '64 kB', ['32 kB', '64 kB', '128 kB', '512 kB']],
    'scanExcludePatterns': ['Scan exclusions (comma-separated)', defaultScanExcludePatterns, []],
  }
}


DEFAULT_COLORS_PALETTE:dict[str,dict[str,str]] = {
    'dark': {
        'text': '#EEEEEE',
        'leafX': '#222222',
        'leafO': '#333333',
        'leafShadow': 'black',
    },
    'light': {
        'text': '#111111',
        'leafX': '#DDDDDD',
        'leafO': '#EEEEEE',
        'leafShadow': '#AAAAAA',
    },
}

SQLiteTranslationDict = {"'":'&prime;'}
SQLiteTranslation     = str.maketrans(SQLiteTranslationDict)
DIR_META_FILE = '.id_pastaELN.json'

minimalDocInForm = {'tags':[], 'comment':'', '':{}}

SORTED_KEYS     = ['name', 'tags', 'comment', 'metaUser', '']
SORTED_DB_KEYS  = ['id', 'type', 'dateCreated','dateModified','dateSync', 'user','branch','gui','client','externalId','dataHash','extractorHash']
DO_NOT_RENDER   = ['image','content','metaVendor','dataHash','extractorHash','type','branch','gui','dateCreated',
                 'dateModified','id','user','name','externalId','client','elnIdentifier','oldIdentifier']

aboutMessage  = '### PASTA-ELN | The favorite ELN for experimental scientists\n\nPASTA-ELN provides a streamlined '\
                'and efficient solution for experimental scientists\n\n to manage and organize raw data alongside '\
                'associated metadata.\n\n'

setupText = """
### Welcome to the PASTA-ELN setup
Three components are needed for proper functioning of PASTA-ELN:
- Configuration of preferences
- Shortcut creation
- Example project

This setup will analyze and (possibly) correct these items.
If an attempt fails, please follow the instructions on this [website](https://pasta-eln.github.io/pasta-eln/install.html#troubleshooting-instructions).
"""


exampleDataString = """
Do you want to create an example project?

This step helps to verify the installation and provides a helpful example for new users.

The project is added to the project group that is currently open; your other projects are not changed. If a
project 'PASTAs Example Project' already exists, it is removed first and its folder is renamed to 'trash_…'.

This step usually takes up to 20 sec, so please be patient. Sometimes, Linux reports that the program
is not responding and asks whether to close or wait. Please wait.
"""

shortcuts = """
## Keyboard shortcuts

### Navigation

| Shortcut | Action |
|---|---|
| **Ctrl+M** | Show measurements |
| **Ctrl+S** | Show samples |
| **Ctrl+W** | Show workflows |
| **Ctrl+D** | Show devices |
| **Ctrl+T** | Show tags |
| **Ctrl+U** | Show unidentified items |

One-letter item type shortcuts are assigned in the item type editor and can vary from these defaults. Use
**Ctrl+<letter>** to show that item type.

### Application actions

| Shortcut | Action |
|---|---|
| **F2** | Test extraction for the selected item |
| **F4** | Download data from the eLabFTW (development mode) |
| **F5** | Upload data to the eLabFTW |
| **F8** | Open the item type editor |
| **F9** | Restart PASTA-ELN |
| **F12** | Capture a screenshot of the main window |
| **Ctrl+?** | Verify database integrity |
| **Ctrl+0** | Configuration |

### Dialog actions

| Shortcut | Action |
|---|---|
| **Ctrl+Return** | Save the current form or dialog |
"""


# Reserved by fixed main-window shortcuts
reservedDocTypeShortcuts = {'t', 'u'}


tableHeaderHelp = """
## You can add custom rows via bottom text area

If you want to add a column:
- to add a normal data field (comment, content, name, type, tags, user, date), enter this field: 'comment'
- to check the existence of an image: enter 'image'
- to get metadata, use a ".": e.g. "metaVendor.fileExtension", "metaUser.stress". Capitalization is important
</ul>
"""

cssStyleHtmlEditors = """
<style> ul {list-style-type: none; padding-left: 0; margin: 0;} a:link {text-decoration: none;}
a:visited {text-decoration: none;} a:hover {text-decoration: none;} a:active {text-decoration: none;} </style>
"""


# FontAwesome 5 icons
allIcons = ['fa5s.address-book', 'fa5s.address-card', 'fa5s.adjust', 'fa5s.align-center', 'fa5s.align-justify',
            'fa5s.align-left', 'fa5s.align-right', 'fa5s.allergies', 'fa5s.ambulance',
            'fa5s.american-sign-language-interpreting', 'fa5s.anchor', 'fa5s.angle-double-down',
            'fa5s.angle-double-left', 'fa5s.angle-double-right', 'fa5s.angle-double-up', 'fa5s.angle-down',
            'fa5s.angle-left', 'fa5s.angle-right', 'fa5s.angle-up', 'fa5s.archive', 'fa5s.arrow-alt-circle-down',
            'fa5s.arrow-alt-circle-left', 'fa5s.arrow-alt-circle-right', 'fa5s.arrow-alt-circle-up',
            'fa5s.arrow-circle-down', 'fa5s.arrow-circle-left', 'fa5s.arrow-circle-right', 'fa5s.arrow-circle-up',
            'fa5s.arrow-down', 'fa5s.arrow-left', 'fa5s.arrow-right', 'fa5s.arrow-up', 'fa5s.arrows-alt',
            'fa5s.arrows-alt-h', 'fa5s.arrows-alt-v', 'fa5s.assistive-listening-systems', 'fa5s.asterisk', 'fa5s.at',
            'fa5s.audio-description', 'fa5s.backward', 'fa5s.balance-scale', 'fa5s.ban', 'fa5s.band-aid',
            'fa5s.barcode', 'fa5s.bars', 'fa5s.baseball-ball', 'fa5s.basketball-ball', 'fa5s.bath',
            'fa5s.battery-empty', 'fa5s.battery-full', 'fa5s.battery-half', 'fa5s.battery-quarter',
            'fa5s.battery-three-quarters', 'fa5s.bed', 'fa5s.beer', 'fa5s.bell', 'fa5s.bell-slash', 'fa5s.bicycle',
            'fa5s.binoculars', 'fa5s.birthday-cake', 'fa5s.blind', 'fa5s.bold', 'fa5s.bolt', 'fa5s.bomb', 'fa5s.book',
            'fa5s.bookmark', 'fa5s.bowling-ball', 'fa5s.box', 'fa5s.box-open', 'fa5s.boxes', 'fa5s.braille',
            'fa5s.briefcase', 'fa5s.briefcase-medical', 'fa5s.bug', 'fa5s.building', 'fa5s.bullhorn', 'fa5s.bullseye',
            'fa5s.burn', 'fa5s.bus', 'fa5s.calculator', 'fa5s.calendar', 'fa5s.calendar-alt', 'fa5s.calendar-check',
            'fa5s.calendar-minus', 'fa5s.calendar-plus', 'fa5s.calendar-times', 'fa5s.camera', 'fa5s.camera-retro',
            'fa5s.capsules', 'fa5s.car', 'fa5s.caret-down', 'fa5s.caret-left', 'fa5s.caret-right',
            'fa5s.caret-square-down', 'fa5s.caret-square-left', 'fa5s.caret-square-right', 'fa5s.caret-square-up',
            'fa5s.caret-up', 'fa5s.cart-arrow-down', 'fa5s.cart-plus', 'fa5s.certificate', 'fa5s.chart-area',
            'fa5s.chart-bar', 'fa5s.chart-line', 'fa5s.chart-pie', 'fa5s.check', 'fa5s.check-circle',
            'fa5s.check-square', 'fa5s.chess', 'fa5s.chess-bishop', 'fa5s.chess-board', 'fa5s.chess-king',
            'fa5s.chess-knight', 'fa5s.chess-pawn', 'fa5s.chess-queen', 'fa5s.chess-rook', 'fa5s.chevron-circle-down',
            'fa5s.chevron-circle-left', 'fa5s.chevron-circle-right', 'fa5s.chevron-circle-up', 'fa5s.chevron-down',
            'fa5s.chevron-left', 'fa5s.chevron-right', 'fa5s.chevron-up', 'fa5s.child', 'fa5s.circle',
            'fa5s.circle-notch', 'fa5s.clipboard', 'fa5s.clipboard-check', 'fa5s.clipboard-list', 'fa5s.clock',
            'fa5s.clone', 'fa5s.closed-captioning', 'fa5s.cloud', 'fa5s.cloud-download-alt', 'fa5s.cloud-upload-alt',
            'fa5s.code', 'fa5s.code-branch', 'fa5s.coffee', 'fa5s.cog', 'fa5s.cogs', 'fa5s.columns', 'fa5s.comment',
            'fa5s.comment-alt', 'fa5s.comment-dots', 'fa5s.comment-slash', 'fa5s.comments', 'fa5s.compass',
            'fa5s.compress', 'fa5s.copy', 'fa5s.copyright', 'fa5s.couch', 'fa5s.credit-card', 'fa5s.crop',
            'fa5s.crosshairs', 'fa5s.cube', 'fa5s.cubes', 'fa5s.cut', 'fa5s.database', 'fa5s.deaf', 'fa5s.desktop',
            'fa5s.diagnoses', 'fa5s.dna', 'fa5s.dollar-sign', 'fa5s.dolly', 'fa5s.dolly-flatbed', 'fa5s.donate',
            'fa5s.dot-circle', 'fa5s.dove', 'fa5s.download', 'fa5s.edit', 'fa5s.eject', 'fa5s.ellipsis-h',
            'fa5s.ellipsis-v', 'fa5s.envelope', 'fa5s.envelope-open', 'fa5s.envelope-square', 'fa5s.eraser',
            'fa5s.euro-sign', 'fa5s.exchange-alt', 'fa5s.exclamation', 'fa5s.exclamation-circle',
            'fa5s.exclamation-triangle', 'fa5s.expand', 'fa5s.expand-arrows-alt', 'fa5s.external-link-alt',
            'fa5s.external-link-square-alt', 'fa5s.eye', 'fa5s.eye-dropper', 'fa5s.eye-slash', 'fa5s.fast-backward',
            'fa5s.fast-forward', 'fa5s.fax', 'fa5s.female', 'fa5s.fighter-jet', 'fa5s.file', 'fa5s.file-alt',
            'fa5s.file-archive', 'fa5s.file-audio', 'fa5s.file-code', 'fa5s.file-excel', 'fa5s.file-image',
            'fa5s.file-medical', 'fa5s.file-medical-alt', 'fa5s.file-pdf', 'fa5s.file-powerpoint', 'fa5s.file-video',
            'fa5s.file-word', 'fa5s.film', 'fa5s.filter', 'fa5s.fire', 'fa5s.fire-extinguisher', 'fa5s.first-aid',
            'fa5s.flag', 'fa5s.flag-checkered', 'fa5s.flask', 'fa5s.folder', 'fa5s.folder-open', 'fa5s.font',
            'fa5s.football-ball', 'fa5s.forward', 'fa5s.frown', 'fa5s.futbol', 'fa5s.gamepad', 'fa5s.gavel', 'fa5s.gem',
            'fa5s.genderless', 'fa5s.gift', 'fa5s.glass-martini', 'fa5s.globe', 'fa5s.golf-ball', 'fa5s.graduation-cap',
            'fa5s.h-square', 'fa5s.hand-holding', 'fa5s.hand-holding-heart', 'fa5s.hand-holding-usd',
            'fa5s.hand-lizard', 'fa5s.hand-paper', 'fa5s.hand-peace', 'fa5s.hand-point-down', 'fa5s.hand-point-left',
            'fa5s.hand-point-right', 'fa5s.hand-point-up', 'fa5s.hand-pointer', 'fa5s.hand-rock', 'fa5s.hand-scissors',
            'fa5s.hand-spock', 'fa5s.hands', 'fa5s.hands-helping', 'fa5s.handshake', 'fa5s.hashtag', 'fa5s.hdd',
            'fa5s.heading', 'fa5s.headphones', 'fa5s.heart', 'fa5s.heartbeat', 'fa5s.history', 'fa5s.hockey-puck',
            'fa5s.home', 'fa5s.hospital', 'fa5s.hospital-alt', 'fa5s.hospital-symbol', 'fa5s.hourglass',
            'fa5s.hourglass-end', 'fa5s.hourglass-half', 'fa5s.hourglass-start', 'fa5s.i-cursor', 'fa5s.id-badge',
            'fa5s.id-card', 'fa5s.id-card-alt', 'fa5s.image', 'fa5s.images', 'fa5s.inbox', 'fa5s.indent',
            'fa5s.industry', 'fa5s.info', 'fa5s.info-circle', 'fa5s.italic', 'fa5s.key', 'fa5s.keyboard',
            'fa5s.language', 'fa5s.laptop', 'fa5s.leaf', 'fa5s.lemon', 'fa5s.level-down-alt', 'fa5s.level-up-alt',
            'fa5s.life-ring', 'fa5s.lightbulb', 'fa5s.link', 'fa5s.lira-sign', 'fa5s.list', 'fa5s.list-alt',
            'fa5s.list-ol', 'fa5s.list-ul', 'fa5s.location-arrow', 'fa5s.lock', 'fa5s.lock-open',
            'fa5s.long-arrow-alt-down', 'fa5s.long-arrow-alt-left', 'fa5s.long-arrow-alt-right',
            'fa5s.long-arrow-alt-up', 'fa5s.low-vision', 'fa5s.magic', 'fa5s.magnet', 'fa5s.male', 'fa5s.map',
            'fa5s.map-marker', 'fa5s.map-marker-alt', 'fa5s.map-pin', 'fa5s.map-signs', 'fa5s.mars', 'fa5s.mars-double',
            'fa5s.mars-stroke', 'fa5s.mars-stroke-h', 'fa5s.mars-stroke-v', 'fa5s.medkit', 'fa5s.meh', 'fa5s.mercury',
            'fa5s.microchip', 'fa5s.microphone', 'fa5s.microphone-slash', 'fa5s.minus', 'fa5s.minus-circle',
            'fa5s.minus-square', 'fa5s.mobile', 'fa5s.mobile-alt', 'fa5s.money-bill-alt', 'fa5s.moon',
            'fa5s.motorcycle', 'fa5s.mouse-pointer', 'fa5s.music', 'fa5s.neuter', 'fa5s.newspaper',
            'fa5s.notes-medical', 'fa5s.object-group', 'fa5s.object-ungroup', 'fa5s.outdent', 'fa5s.paint-brush',
            'fa5s.pallet', 'fa5s.paper-plane', 'fa5s.paperclip', 'fa5s.parachute-box', 'fa5s.paragraph', 'fa5s.paste',
            'fa5s.pause', 'fa5s.pause-circle', 'fa5s.paw', 'fa5s.pen-square', 'fa5s.pencil-alt', 'fa5s.people-carry',
            'fa5s.percent', 'fa5s.phone', 'fa5s.phone-slash', 'fa5s.phone-square', 'fa5s.phone-volume',
            'fa5s.piggy-bank', 'fa5s.pills', 'fa5s.plane', 'fa5s.play', 'fa5s.play-circle', 'fa5s.plug', 'fa5s.plus',
            'fa5s.plus-circle', 'fa5s.plus-square', 'fa5s.podcast', 'fa5s.poo', 'fa5s.pound-sign', 'fa5s.power-off',
            'fa5s.prescription-bottle', 'fa5s.prescription-bottle-alt', 'fa5s.print', 'fa5s.procedures',
            'fa5s.puzzle-piece', 'fa5s.qrcode', 'fa5s.question', 'fa5s.question-circle', 'fa5s.quidditch',
            'fa5s.quote-left', 'fa5s.quote-right', 'fa5s.random', 'fa5s.recycle', 'fa5s.redo', 'fa5s.redo-alt',
            'fa5s.registered', 'fa5s.reply', 'fa5s.reply-all', 'fa5s.retweet', 'fa5s.ribbon', 'fa5s.road',
            'fa5s.rocket', 'fa5s.rss', 'fa5s.rss-square', 'fa5s.ruble-sign', 'fa5s.rupee-sign', 'fa5s.save',
            'fa5s.search', 'fa5s.search-minus', 'fa5s.search-plus', 'fa5s.seedling', 'fa5s.server', 'fa5s.share',
            'fa5s.share-alt', 'fa5s.share-alt-square', 'fa5s.share-square', 'fa5s.shekel-sign', 'fa5s.shield-alt',
            'fa5s.ship', 'fa5s.shipping-fast', 'fa5s.shopping-bag', 'fa5s.shopping-basket', 'fa5s.shopping-cart',
            'fa5s.shower', 'fa5s.sign', 'fa5s.sign-in-alt', 'fa5s.sign-language', 'fa5s.sign-out-alt', 'fa5s.signal',
            'fa5s.sitemap', 'fa5s.sliders-h', 'fa5s.smile', 'fa5s.smoking', 'fa5s.snowflake', 'fa5s.sort',
            'fa5s.sort-alpha-down', 'fa5s.sort-alpha-up', 'fa5s.sort-amount-down', 'fa5s.sort-amount-up',
            'fa5s.sort-down', 'fa5s.sort-numeric-down', 'fa5s.sort-numeric-up', 'fa5s.sort-up', 'fa5s.space-shuttle',
            'fa5s.spinner', 'fa5s.square', 'fa5s.square-full', 'fa5s.star', 'fa5s.star-half', 'fa5s.step-backward',
            'fa5s.step-forward', 'fa5s.stethoscope', 'fa5s.sticky-note', 'fa5s.stop', 'fa5s.stop-circle',
            'fa5s.stopwatch', 'fa5s.street-view', 'fa5s.strikethrough', 'fa5s.subscript', 'fa5s.subway',
            'fa5s.suitcase', 'fa5s.sun', 'fa5s.superscript', 'fa5s.sync', 'fa5s.sync-alt', 'fa5s.syringe', 'fa5s.table',
            'fa5s.table-tennis', 'fa5s.tablet', 'fa5s.tablet-alt', 'fa5s.tablets', 'fa5s.tachometer-alt', 'fa5s.tag',
            'fa5s.tags', 'fa5s.tape', 'fa5s.tasks', 'fa5s.taxi', 'fa5s.terminal', 'fa5s.text-height', 'fa5s.text-width',
            'fa5s.th', 'fa5s.th-large', 'fa5s.th-list', 'fa5s.thermometer', 'fa5s.thermometer-empty',
            'fa5s.thermometer-full', 'fa5s.thermometer-half', 'fa5s.thermometer-quarter',
            'fa5s.thermometer-three-quarters', 'fa5s.thumbs-down', 'fa5s.thumbs-up', 'fa5s.thumbtack',
            'fa5s.ticket-alt', 'fa5s.times', 'fa5s.times-circle', 'fa5s.tint', 'fa5s.toggle-off', 'fa5s.toggle-on',
            'fa5s.trademark', 'fa5s.train', 'fa5s.transgender', 'fa5s.transgender-alt', 'fa5s.trash', 'fa5s.trash-alt',
            'fa5s.tree', 'fa5s.trophy', 'fa5s.truck', 'fa5s.truck-loading', 'fa5s.truck-moving', 'fa5s.tty', 'fa5s.tv',
            'fa5s.umbrella', 'fa5s.underline', 'fa5s.undo', 'fa5s.undo-alt', 'fa5s.universal-access', 'fa5s.university',
            'fa5s.unlink', 'fa5s.unlock', 'fa5s.unlock-alt', 'fa5s.upload', 'fa5s.user', 'fa5s.user-circle',
            'fa5s.user-md', 'fa5s.user-plus', 'fa5s.user-secret', 'fa5s.user-times', 'fa5s.users', 'fa5s.utensil-spoon',
            'fa5s.utensils', 'fa5s.venus', 'fa5s.venus-double', 'fa5s.venus-mars', 'fa5s.vial', 'fa5s.vials',
            'fa5s.video', 'fa5s.video-slash', 'fa5s.volleyball-ball', 'fa5s.volume-down', 'fa5s.volume-off',
            'fa5s.volume-up', 'fa5s.warehouse', 'fa5s.weight', 'fa5s.wheelchair', 'fa5s.wifi', 'fa5s.window-close',
            'fa5s.window-maximize', 'fa5s.window-minimize', 'fa5s.window-restore', 'fa5s.wine-glass', 'fa5s.won-sign',
            'fa5s.wrench', 'fa5s.x-ray', 'fa5s.yen-sign']

"""Default color values."""

THEME_COLOR_VALUES = {
  'dark': {'background': {'base': '#202124', 'input': '#3f4042', 'list': {}, 'panel': {'darken': 0.3}, 'popup': {'lighten': 0.3},
                          'table': {'darken': 0.5}, 'textarea': {'darken': 0.13}, 'title': {'darken': 0.3}},
           'border': {'base': '#3f4042', 'input': {'transparent': 0}},
           'foreground': {'base': '#e4e7eb', 'defaultButton.disabledBackground': {'transparent': 0.2},
                          'disabled': {'transparent': 0.4}, 'disabledSelectionBackground': {'transparent': 0.2},
                          'icon': {'darken': 0.01}, 'icon.unfocused': {'transparent': 0.6},
                          'input.placeholder': {'transparent': 0.6},
                          'progressBar.disabledBackground': {'transparent': 0.2},
                          'slider.disabledBackground': {'transparent': 0.2},
                          'sliderTrack.inactiveBackground': {'transparent': 0.1}}, 'input.background': '#3f4042',
           'inputButton.hoverBackground': '#ffffff25', 'linkVisited': '#c58af8',
           'list.alternateBackground': '#ffffff0c', 'list.hoverBackground': '#ffffff13',
           'menubar.selectionBackground': '#ffffff25', 'popupItem.checkbox.background': '#ffffff19',
           'popupItem.selectionBackground': '#ffffff22',
           'primary': {'base': '#8ab4f7', 'button.activeBackground': {'darken': 0.14, 'transparent': 0.23},
                       'button.hoverBackground': {'darken': 0.1, 'transparent': 0.11},
                       'defaultButton.activeBackground': {'darken': 0.12},
                       'defaultButton.hoverBackground': {'darken': 0.06},
                       'list.inactiveSelectionBackground': {'lighten': 0.2, 'transparent': 0.15},
                       'list.selectionBackground': {'darken': 0.2, 'transparent': 0.4},
                       'progressBar.background': {'darken': 0.1},
                       'selection.background': {'darken': 0.2, 'lighten': 0.1, 'transparent': 0.4},
                       'sliderHandle.activeBackground': {'darken': 0.09},
                       'table.inactiveSelectionBackground': {'lighten': 0.2, 'transparent': 0.18},
                       'table.selectionBackground': {'darken': 0.2, 'transparent': 0.55},
                       'textarea.selectionBackground': {'darken': 0.2, 'lighten': 0.1, 'transparent': 0.4}},
           'scrollbar.background': '#ffffff10', 'scrollbarSlider.activeBackground': '#ffffff60',
           'scrollbarSlider.background': '#ffffff30', 'scrollbarSlider.disabledBackground': '#ffffff15',
           'scrollbarSlider.hoverBackground': '#ffffff45', 'statusBar.background': '#2a2b2e',
           'statusBarItem.activeBackground': '#ffffff34', 'statusBarItem.hoverBackground': '#ffffff22',
           'tab.activeBackground': '#ffffff00', 'tab.hoverBackground': '#ffffff18',
           'tabCloseButton.hoverBackground': '#ffffff25', 'table.alternateBackground': '#ffffff15',
           'tableSectionHeader.background': '#3f4042', 'textarea.inactiveSelectionBackground': '#ffffff20',
           'toolbar.activeBackground': '#ffffff34', 'toolbar.background': '#333333',
           'toolbar.hoverBackground': '#ffffff22', 'tree.inactiveIndentGuidesStroke': '#ffffff35',
           'tree.indentGuidesStroke': '#ffffff60', 'treeSectionHeader.background': '#3f4042'},
  'light': {'background': {'base': '#f8f9fa', 'input': '#f8f9fa', 'list': {}, 'panel': {'lighten': 0.5}, 'popup': {'lighten': 0.2},
                           'table': {'lighten': 0.5}, 'textarea': {'lighten': 0.25}, 'title': {'darken': 0.04}},
            'border': {'base': '#dadce0', 'input': {}},
            'foreground': {'base': '#4d5157', 'defaultButton.disabledBackground': {'transparent': 0.25},
                           'disabled': {'transparent': 0.4}, 'disabledSelectionBackground': {'transparent': 0.25},
                           'icon': {'darken': 0.05}, 'icon.unfocused': {'transparent': 0.6},
                           'input.placeholder': {'transparent': 0.6},
                           'progressBar.disabledBackground': {'transparent': 0.25},
                           'slider.disabledBackground': {'transparent': 0.25},
                           'sliderTrack.inactiveBackground': {'transparent': 0.2}}, 'input.background': '#f8f9fa',
            'inputButton.hoverBackground': '#00000018', 'linkVisited': '#660098',
            'list.alternateBackground': '#00000009', 'list.hoverBackground': '#00000013',
            'menubar.selectionBackground': '#00000020', 'popupItem.checkbox.background': '#00000019',
            'popupItem.selectionBackground': '#00000022',
            'primary': {'base': '#1a73e8', 'button.activeBackground': {'darken': 0.03, 'transparent': 0.24},
                        'button.hoverBackground': {'darken': 0.03, 'transparent': 0.1},
                        'defaultButton.activeBackground': {'lighten': 0.3},
                        'defaultButton.hoverBackground': {'lighten': 0.1},
                        'list.inactiveSelectionBackground': {'darken': 0.43, 'transparent': 0.09},
                        'list.selectionBackground': {'lighten': 0.2, 'transparent': 0.35},
                        'progressBar.background': {'lighten': 0.2},
                        'selection.background': {'lighten': 0.3, 'transparent': 0.5},
                        'sliderHandle.activeBackground': {'lighten': 0.2},
                        'table.inactiveSelectionBackground': {'darken': 0.43, 'transparent': 0.09},
                        'table.selectionBackground': {'lighten': 0.1, 'transparent': 0.5},
                        'textarea.selectionBackground': {'lighten': 0.3, 'transparent': 0.5}},
            'scrollbar.background': '#00000010', 'scrollbarSlider.activeBackground': '#00000060',
            'scrollbarSlider.background': '#00000040', 'scrollbarSlider.disabledBackground': '#00000015',
            'scrollbarSlider.hoverBackground': '#00000050', 'statusBar.background': '#dfe1e5',
            'statusBarItem.activeBackground': '#00000024', 'statusBarItem.hoverBackground': '#00000015',
            'tab.activeBackground': '#00000000', 'tab.hoverBackground': '#00000015',
            'tabCloseButton.hoverBackground': '#00000020', 'table.alternateBackground': '#00000012',
            'tableSectionHeader.background': '#dadce0', 'textarea.inactiveSelectionBackground': '#00000015',
            'toolbar.activeBackground': '#00000024', 'toolbar.background': '#ebebeb',
            'toolbar.hoverBackground': '#00000015', 'tree.inactiveIndentGuidesStroke': '#00000030',
            'tree.indentGuidesStroke': '#00000050', 'treeSectionHeader.background': '#dadce0'}
}
ACCENT_COLORS = {
  'dark': {
    'blue': '#8ab4f7',
    'graphite': '#898a8f',
    'green': '#4caf50',
    'orange': '#ff9800',
    'pink': '#c7457f',
    'purple': '#af52bf',
    'red': '#f6685e',
    'yellow': '#ffeb3b',
  },
  'light': {
    'blue': '#1a73e8',
    'graphite': '#898a8f',
    'green': '#4caf50',
    'orange': '#ff9800',
    'pink': '#c7457f',
    'purple': '#9c27b0',
    'red': '#f44336',
    'yellow': '#f4c65f',
  },
}
