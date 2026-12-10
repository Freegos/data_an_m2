#!/usr/bin/env python3
"""Petite bibliothèque d'édition sûre pour les workspaces FME (.fmw).

À importer depuis un script de modification :

    import sys; sys.path.insert(0, r"<chemin du skill>/scripts")
    from fmw_edit import Fmw
    w = Fmw("source.fmw")
    w.replace('IN_FORMAT { "%d-%m-%Y" }', 'IN_FORMAT { "%m-%d-%Y" }')      # partie 2
    w.set_xform_parm("DateTimeConverter_2", "IN_FORMAT", "%m-%d-%Y")       # partie 1
    w.save("copie.fmw")

Principes : chaque remplacement vérifie le nombre d'occurrences (sinon exception,
rien n'est écrit) ; les fins de ligne et l'encodage du fichier sont conservés ;
on écrit toujours vers un NOUVEAU fichier.
"""
import re
import uuid
from xml.sax.saxutils import escape as _xml_escape

from fmw_inspect import fme_encode, fme_decode  # noqa: F401  (réexportés)

END_MARK = '#! </WORKSPACE>'


def xml_attr(value):
    """Échappe une valeur pour un attribut XML de la partie 1 (après encodage FME éventuel)."""
    return _xml_escape(value, {'"': '&quot;', "'": '&apos;'})


class Fmw:
    def __init__(self, path):
        with open(path, encoding='utf-8', newline='') as f:
            self.text = f.read()
        self.nl = '\r\n' if '\r\n' in self.text[:2000] else '\n'
        if END_MARK not in self.text:
            raise ValueError('Pas de "#! </WORKSPACE>" : ce n\'est pas un .fmw enregistré par Workbench')

    # --- découpage -------------------------------------------------------------
    @property
    def _cut(self):
        i = self.text.index(END_MARK)
        return self.text.index('\n', i) + 1

    @property
    def xml_part(self):
        return self.text[:self._cut]

    @property
    def mapping_part(self):
        return self.text[self._cut:]

    # --- remplacements contrôlés -----------------------------------------------
    def replace(self, old, new, count=1, part=None):
        """Remplace `old` qui doit apparaître exactement `count` fois (dans part='xml'|'mapping'|None=tout)."""
        if part is None:
            n = self.text.count(old)
            if n != count:
                raise ValueError(f'{old[:80]!r} : attendu {count} occurrence(s), trouvé {n}')
            self.text = self.text.replace(old, new)
            return
        x, m = self.xml_part, self.mapping_part
        target = x if part == 'xml' else m
        n = target.count(old)
        if n != count:
            raise ValueError(f'[{part}] {old[:80]!r} : attendu {count} occurrence(s), trouvé {n}')
        target = target.replace(old, new)
        self.text = (target + m) if part == 'xml' else (x + target)

    # --- identifiants ------------------------------------------------------------
    def max_id(self):
        return max(int(i) for i in re.findall(r'#!\s+IDENTIFIER="(\d+)"', self.xml_part))

    def next_id(self):
        return self.max_id() + 1

    # --- blocs de la partie 1 -----------------------------------------------------
    def block(self, tag, identifier):
        """Retourne (début, fin, texte) du bloc <TRANSFORMER|FEAT_LINK|FEATURE_TYPE ... IDENTIFIER="n">."""
        nl = self.nl
        pat = re.compile(rf'#! <{tag}{nl}#!   IDENTIFIER="{identifier}"{nl}.*?(?:#! </{tag}>|#! />){nl}', re.S)
        m = pat.search(self.xml_part)
        if not m:
            raise KeyError(f'{tag} IDENTIFIER={identifier} introuvable')
        return m.start(), m.end(), m.group(0)

    def transformer_id(self, xformer_name):
        """IDENTIFIER d'un transformer à partir de son nom d'instance (XFORMER_NAME)."""
        enc = xml_attr(xformer_name)
        for m in re.finditer(r'#! <TRANSFORMER\r?\n#!   IDENTIFIER="(\d+)"(.*?)#! </TRANSFORMER>', self.xml_part, re.S):
            if f'PARM_NAME="XFORMER_NAME" PARM_VALUE="{enc}"' in m.group(2):
                return m.group(1)
        raise KeyError(f'transformer {xformer_name!r} introuvable')

    def insert_after_block(self, tag, identifier, new_block):
        _, end, _ = self.block(tag, identifier)
        self.text = self.text[:end] + new_block + self.text[end:]

    def set_xform_parm(self, xformer_name, parm, raw_value):
        """Fixe un XFORM_PARM dans la partie 1. `raw_value` = valeur telle que FME la stocke
        (déjà en encodage FME si ce paramètre l'utilise) ; l'échappement XML est fait ici."""
        tid = self.transformer_id(xformer_name)
        start, end, blk = self.block('TRANSFORMER', tid)
        pat = re.compile(rf'(<XFORM_PARM PARM_NAME="{re.escape(parm)}" PARM_VALUE=")[^"]*(")')
        if len(pat.findall(blk)) != 1:
            raise KeyError(f'{xformer_name}.{parm} absent ou ambigu')
        blk2 = pat.sub(lambda m: m.group(1) + xml_attr(raw_value) + m.group(2), blk)
        self.text = self.text[:start] + blk2 + self.text[end:]

    def add_link(self, source_id, source_port_desc, target_id, target_port_desc='fi 0 ', template_link_id=None):
        """Ajoute un FEAT_LINK (partie 1) en copiant le style d'un lien existant.
        Ports : 'fo <index> <NOM>' / 'fi <index> <NOM>' ; lecteur source ou écrivain cible = '-1'.
        La partie 2 doit être mise à jour séparément (INPUT FEATURE_TYPE <XFORMER_NAME>_<PORT>)."""
        if template_link_id is None:
            template_link_id = re.findall(r'#! <FEAT_LINK\r?\n#!   IDENTIFIER="(\d+)"', self.xml_part)[0]
        _, _, tpl = self.block('FEAT_LINK', template_link_id)
        new_id = self.next_id()
        blk = re.sub(r'IDENTIFIER="\d+"', f'IDENTIFIER="{new_id}"', tpl, count=1)
        blk = re.sub(r'SOURCE_NODE="\d+"', f'SOURCE_NODE="{source_id}"', blk)
        blk = re.sub(r'TARGET_NODE="\d+"', f'TARGET_NODE="{target_id}"', blk)
        blk = re.sub(r'SOURCE_PORT_DESC="[^"]*"', f'SOURCE_PORT_DESC="{xml_attr(source_port_desc)}"', blk)
        blk = re.sub(r'TARGET_PORT_DESC="[^"]*"', f'TARGET_PORT_DESC="{xml_attr(target_port_desc)}"', blk)
        blk = re.sub(r'EXTRA_POINTS="[^"]*"', 'EXTRA_POINTS=""', blk)
        self.insert_after_block('FEAT_LINK', template_link_id, blk)
        return new_id

    def clone_transformer(self, xformer_name, new_name, dx=0.0, dy=-200.0):
        """Duplique un transformer (même TYPE/VERSION) dans la partie 1 avec un nouvel IDENTIFIER,
        un nouveau XFORMER_NAME et une position décalée. Retourne le nouvel IDENTIFIER.
        Les paramètres se modifient ensuite avec set_xform_parm ; la FACTORY_DEF de la partie 2
        se duplique avec clone_factories."""
        tid = self.transformer_id(xformer_name)
        _, _, blk = self.block('TRANSFORMER', tid)
        new_id = self.next_id()
        x, y = map(float, re.search(r'POSITION="([-\d.e]+) ([-\d.e]+)"', blk).groups())
        nx, ny = x + dx, y + dy
        blk = blk.replace(f'IDENTIFIER="{tid}"', f'IDENTIFIER="{new_id}"', 1)
        blk = re.sub(r'POSITION="[^"]*"', f'POSITION="{nx} {ny}"', blk)
        blk = re.sub(r'BOUNDING_RECT="[-\d.e]+ [-\d.e]+ ', f'BOUNDING_RECT="{nx} {ny} ', blk)
        orders = [int(o) for o in re.findall(r'ORDER="(\d+)"', self.xml_part)]
        blk = re.sub(r'ORDER="\d+"', f'ORDER="{max(orders) + 1}"', blk, count=1)
        blk = blk.replace(f'PARM_NAME="XFORMER_NAME" PARM_VALUE="{xml_attr(xformer_name)}"',
                          f'PARM_NAME="XFORMER_NAME" PARM_VALUE="{xml_attr(new_name)}"')
        self.insert_after_block('TRANSFORMER', tid, blk)
        return str(new_id)

    # --- partie 2 -----------------------------------------------------------------
    def factory_lines(self, xformer_name):
        """Lignes de la partie 2 qui définissent ce transformer (factory principale + annexes
        <nom>_<Rejected>, <nom>_INPUT, ...) avec les lignes DEFAULT_MACRO / séparateurs qui suivent."""
        lines = self.mapping_part.splitlines(keepends=True)
        pat = re.compile(rf'FACTORY_NAME (\{{ |"|){re.escape(xformer_name)}(_\S*?)?( \}}|"| )')
        out = []
        for i, l in enumerate(lines):
            if l.startswith('FACTORY_DEF') and pat.search(l):
                out.append(l)
        return out

    def clone_factories(self, xformer_name, new_name, input_stream=None):
        """Duplique les FACTORY_DEF d'un transformer sous un nouveau nom (flux renommés
        <ancien>_PORT -> <nouveau>_PORT). `input_stream` remplace le flux d'entrée unique.
        Insère le tout juste après le dernier bloc de l'original. Retourne le texte inséré."""
        lines = self.factory_lines(xformer_name)
        if not lines:
            raise KeyError(f'aucune FACTORY_DEF pour {xformer_name}')
        new = []
        for l in lines:
            l2 = re.sub(rf'(?<![\w]){re.escape(xformer_name)}(?=[_ }}"<])', new_name, l)
            if input_stream and ' INPUT ' in l2 and 'FACTORY_NAME { ' + new_name + ' }' in l2:
                l2 = re.sub(r'INPUT  FEATURE_TYPE \S+', f'INPUT  FEATURE_TYPE {input_stream}', l2, count=1)
            new.append(l2)
        last = lines[-1]
        block = ''.join(new)
        m = self.mapping_part
        idx = m.index(last) + len(last)
        cut = self._cut
        self.text = self.text[:cut + idx] + block + self.text[cut + idx:]
        return block

    def add_factory_input(self, xformer_name, stream, port=None):
        """Ajoute `INPUT [PORT] FEATURE_TYPE <stream>` à la factory principale d'un transformer
        (ex. brancher un flux de plus sur une Junction)."""
        main = [l for l in self.factory_lines(xformer_name) if f'FACTORY_NAME {{ {xformer_name} }}' in l]
        if len(main) != 1:
            raise KeyError(f'factory principale de {xformer_name} introuvable ou ambiguë')
        l = main[0]
        ins = f'    INPUT {port + " " if port else " "}FEATURE_TYPE {stream}'
        i = l.rfind('INPUT ')
        j = l.index('    ', i) if '    ' in l[i:] else len(l.rstrip('\r\n'))
        new_l = l[:j] + ins + l[j:]
        self.replace(l, new_l, part='mapping')

    # --- sortie ----------------------------------------------------------------------
    def save(self, path, new_guid=True):
        if new_guid:
            self.text = re.sub(r'FME_DOCUMENT_GUID="[0-9a-f-]+"',
                               f'FME_DOCUMENT_GUID="{uuid.uuid4()}"', self.text, count=1)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(self.text)
        return path
