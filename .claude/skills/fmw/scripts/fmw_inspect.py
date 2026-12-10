#!/usr/bin/env python3
"""Inspecte un workspace FME Form (.fmw) : graphe, paramètres décodés, contrôles de cohérence.

Usage :
  python fmw_inspect.py fichier.fmw            # résumé du graphe
  python fmw_inspect.py fichier.fmw --params   # + paramètres non vides, décodés
  python fmw_inspect.py fichier.fmw --check    # + contrôles (code retour 1 si erreur)
"""
import argparse, base64, json, re, sys
import xml.etree.ElementTree as ET

TOKENS = {
    'space': ' ', 'lf': '\n', 'cr': '\r', 'tab': '\t', 'comma': ',', 'semicolon': ';',
    'openparen': '(', 'closeparen': ')', 'openbracket': '[', 'closebracket': ']',
    'opencurly': '{', 'closecurly': '}', 'lt': '<', 'gt': '>', 'quote': '"', 'apos': "'",
    'at': '@', 'dollar': '$', 'solidus': '/', 'backslash': '\\', 'pipe': '|', 'amp': '&',
    'bell': '\a',
}
_TOK = re.compile(r'<(u[0-9a-fA-F]{4}|' + '|'.join(TOKENS) + r')>')


def fme_decode(s, passes=2):
    """Décode l'encodage FME (<space>, <u00e9>…). 2 passes pour les valeurs doublement encodées."""
    if not s:
        return s
    for _ in range(passes):
        s = _TOK.sub(lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] == 'u' and len(m.group(1)) == 5
                     else TOKENS[m.group(1)], s)
    return s


def fme_encode(s):
    """Encodage FME simple (une couche) : caractères spéciaux et non-ASCII."""
    rev = {v: k for k, v in TOKENS.items()}
    out = []
    for ch in s:
        if ch in rev:
            out.append(f'<{rev[ch]}>')
        elif ord(ch) > 127:
            out.append(f'<u{ord(ch):04x}>')
        else:
            out.append(ch)
    return ''.join(out)


def split_parts(text):
    """Retourne (xml_workspace, mapping_text)."""
    xml, mapping, in_xml = [], [], True
    for line in text.splitlines(keepends=True):
        if in_xml:
            if line.startswith('#!'):
                body = line[3:] if line.startswith('#! ') else line[2:]
                xml.append(body)
                if '</WORKSPACE>' in line:
                    in_xml = False
            # lignes '#    ' (commentaire de ligne de commande) ignorées
        else:
            mapping.append(line)
    xml_text = ''.join(l for l in xml if not l.lstrip().startswith('<?xml'))
    return xml_text, ''.join(mapping)


def load(path):
    text = open(path, encoding='utf-8').read()
    xml_text, mapping = split_parts(text)
    return ET.fromstring(xml_text), mapping


def build(ws):
    nodes = {}
    for ft in ws.iter('FEATURE_TYPE'):
        if ft.get('IDENTIFIER'):
            kind = 'READER' if ft.get('IS_SOURCE') == 'true' else 'WRITER'
            nodes[ft.get('IDENTIFIER')] = dict(kind=kind, name=ft.get('NODE_NAME'), keyword=ft.get('KEYWORD'),
                                               outputs=['-1'] if kind == 'READER' else [])
    for t in ws.iter('TRANSFORMER'):
        parms = {p.get('PARM_NAME'): p.get('PARM_VALUE') or '' for p in t.iter('XFORM_PARM')}
        nodes[t.get('IDENTIFIER')] = dict(kind='T', type=t.get('TYPE'), version=t.get('VERSION'),
                                          enabled=t.get('ENABLED'), name=parms.get('XFORMER_NAME', t.get('TYPE')),
                                          parms=parms, outputs=[o.get('NAME') for o in t.iter('OUTPUT_FEAT')])
    links = [l.attrib for l in ws.iter('FEAT_LINK')]
    return nodes, links


def label(n):
    if n['kind'] == 'T':
        return f"{n['name']} [{n['type']} v{n['version']}]"
    return f"{n['kind']} {n['name']} ({n['keyword']})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('fmw')
    ap.add_argument('--params', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')

    ws, mapping = load(a.fmw)
    nodes, links = build(ws)
    print(f"# {a.fmw}\nFME {ws.get('LAST_SAVE_BUILD')}")

    print('\n## Lecteurs / écrivains')
    for d in ws.find('DATASETS').iter('DATASET'):
        print(f"  {d.get('ROLE'):6} {d.get('FORMAT'):10} {d.get('KEYWORD'):10} {d.get('DATASET')}")
    form = (ws.find('USER_PARAMETERS').get('FORM') if ws.find('USER_PARAMETERS') is not None else None)
    if form:
        for p in json.loads(base64.b64decode(form)).get('parameters', []):
            print(f"  param {p.get('name')} = {p.get('defaultValue')}")

    print('\n## Transformers')
    for nid, n in nodes.items():
        if n['kind'] == 'T':
            off = '' if n['enabled'] == 'true' else '  [DÉSACTIVÉ]'
            print(f"  [{nid}] {label(n)}  ports={n['outputs']}{off}")
            if a.params:
                for k, v in sorted(n['parms'].items()):
                    if v and k != 'XFORMER_NAME' and v != '<Unused>':
                        dv = fme_decode(v).replace('\n', '⏎').replace('\a', '·')
                        print(f"        {k} = {dv[:300]}")

    print('\n## Liens')
    for l in links:
        s, t = nodes.get(l['SOURCE_NODE']), nodes.get(l['TARGET_NODE'])
        sl = label(s) if s else f"?{l['SOURCE_NODE']}"
        tl = label(t) if t else f"?{l['TARGET_NODE']}"
        print(f"  {sl} :{fme_decode(l['SOURCE_PORT_DESC'])}  ->  {tl} :{fme_decode(l['TARGET_PORT_DESC'])}"
              + ('' if l.get('ENABLED') == 'true' else '  [DÉSACTIVÉ]'))

    if a.check:
        errors, warns = [], []
        ids = [e.get('IDENTIFIER') for e in ws.iter() if e.get('IDENTIFIER')]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            errors.append(f'IDENTIFIER en double : {sorted(dup)}')
        for l in links:
            for k in ('SOURCE_NODE', 'TARGET_NODE'):
                if l[k] not in nodes:
                    errors.append(f"lien {l['IDENTIFIER']} : {k}={l[k]} inexistant")
        names = [n['name'] for n in nodes.values() if n['kind'] == 'T']
        for nm in {x for x in names if names.count(x) > 1}:
            errors.append(f'XFORMER_NAME en double : {nm}')
        for n in nodes.values():
            if n['kind'] == 'T' and n['enabled'] == 'true' and f"{{ {n['name']} }}" not in mapping \
                    and f"{{ {n['name']}_" not in mapping:
                errors.append(f"{n['name']} : aucune FACTORY_DEF dans la partie 2 (régénérer via Workbench)")
        linked = {(l['SOURCE_NODE'], fme_decode(l['SOURCE_PORT_DESC'].split(' ', 2)[-1]).upper()) for l in links}
        infos = []
        for nid, n in nodes.items():
            if n['kind'] != 'T' or n['enabled'] != 'true':
                continue
            free = [fme_decode(p) for p in n['outputs'] if (nid, fme_decode(p).upper()) not in linked]
            rejected = [p for p in free if p.upper() == '<REJECTED>']
            ports = [p for p in free if not p.startswith('<')]
            # port principal (1er) ou ports nommés d'un TestFilter/AttributeFilter : perte probable
            main = [p for p in ports if p == fme_decode(n['outputs'][0]) or n['type'] in ('TestFilter', 'Tester', 'AttributeFilter')]
            for p in main:
                warns.append(f"{n['name']} : port '{p}' non relié (ses données sont perdues)")
            others = [p for p in ports if p not in main]
            if others:
                infos.append(f"{n['name']} : ports secondaires non reliés {others}")
            if rejected:
                infos.append(f"{n['name']} : <REJECTED> non relié (selon le paramètre du workspace, un rejet arrête la traduction)")
        if not any(n['kind'] == 'WRITER' for n in nodes.values()):
            warns.append('aucun écrivain : rien ne sera écrit')
        for n in nodes.values():
            if n['kind'] == 'WRITER' and not any(l['TARGET_NODE'] == k for k, m in nodes.items() if m is n for l in links):
                warns.append(f"écrivain {n['name']} sans lien entrant")
        abs_paths = set(re.findall(r'DEFAULT_MACRO \w+ (/Users/\S+|[A-Z]:\\\S+)', mapping))
        if abs_paths:
            warns.append(f'{len(abs_paths)} chemin(s) absolu(s) dans les paramètres publiés (machine d\'origine)')
        print('\n## Contrôles')
        for e in errors:
            print('  ERREUR  ' + e)
        for w in warns:
            print('  ALERTE  ' + w)
        for i in infos:
            print('  info    ' + i)
        if not errors and not warns:
            print('  OK')
        sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
