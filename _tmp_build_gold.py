import re
import sys

sys.path.insert(0, '.claude/skills/fmw/scripts')
from fmw_edit import Fmw

fmw = Fmw('fme/03_gold.fmw')

# Discover all FEATURE_TYPE identifiers by name
ft_map = {}
for m in re.finditer(
    r'<FEATURE_TYPE\b([^>]*)>', fmw.xml_part
):
    attrs = m.group(1)
    id_m = re.search(r'IDENTIFIER="(\d+)"', attrs)
    name_m = re.search(r'(?:FEATURE_TYPE_NAME|NODE_NAME|NAME)="([^"]+)"', attrs)
    is_src_m = re.search(r'IS_SOURCE="(true|false)"', attrs)
    if id_m and name_m:
        ft_id = id_m.group(1)
        ft_name = name_m.group(1)
        is_src = is_src_m.group(1) if is_src_m else 'unknown'
        ft_map[(ft_name, is_src)] = ft_id

def src_id(name):
    return ft_map.get((name, 'true'))

def dst_id(name):
    return ft_map.get((name, 'false'))

# 1. Clone transformers for D_GROUPE
fmw.clone_transformer('Creator', 'Creator_D_GROUPE_0', dx=0, dy=-250)
fmw.clone_transformer('Counter', 'Counter_D_GROUPE', dx=300, dy=-250)
fmw.clone_transformer('AttributeManager', 'Attr_D_GROUPE', dx=600, dy=-250)

# 2. Clone transformers for D_DEPUTE
fmw.clone_transformer('Creator', 'Creator_D_DEPUTE_0', dx=0, dy=-500)
fmw.clone_transformer('Counter', 'Counter_D_DEPUTE', dx=300, dy=-500)
fmw.clone_transformer('FeatureJoiner', 'Join_D_DEPUTE_GROUPE', dx=600, dy=-500)
fmw.clone_transformer('AttributeManager', 'Attr_D_DEPUTE', dx=900, dy=-500)

# 3. Clone transformers for D_DATE_HEURE
fmw.clone_transformer('Creator', 'Creator_D_DATE_0', dx=0, dy=-750)
fmw.clone_transformer('DuplicateFilter', 'Dup_D_DATE', dx=300, dy=-750)
fmw.clone_transformer('DateTimeConverter', 'DateConv_D_DATE', dx=600, dy=-750)
fmw.clone_transformer('Counter', 'Counter_D_DATE', dx=900, dy=-750)
fmw.clone_transformer('AttributeManager', 'Attr_D_DATE', dx=1200, dy=-750)

# 4. Clone transformers for F_INTERVENTION
fmw.clone_transformer('FeatureJoiner', 'Join_F_INT_DATE', dx=0, dy=-1050)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INT_DEP', dx=300, dy=-1050)
fmw.clone_transformer('Counter', 'Counter_F_INT', dx=600, dy=-1050)
fmw.clone_transformer('AttributeManager', 'Attr_F_INT', dx=900, dy=-1050)

# 5. Clone transformers for F_INTERRUPTION
fmw.clone_transformer('Sorter', 'Sorter_F_INTERR', dx=0, dy=-1350)
fmw.clone_transformer('AttributeManager', 'Attr_F_INTERR_Adj', dx=300, dy=-1350)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INTERR_DATE', dx=600, dy=-1350)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INTERR_DEP1', dx=900, dy=-1350)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INTERR_DEP2', dx=1200, dy=-1350)
fmw.clone_transformer('Counter', 'Counter_F_INTERR', dx=1500, dy=-1350)
fmw.clone_transformer('AttributeManager', 'Attr_F_INTERR', dx=1800, dy=-1350)

# 6. Clone transformers for F_VOTE
fmw.clone_transformer('FeatureJoiner', 'Join_F_VOTE_SCRUTIN', dx=0, dy=-1650)
fmw.clone_transformer('TestFilter', 'Test_F_VOTE_RULES', dx=300, dy=-1650)
fmw.clone_transformer('FeatureJoiner', 'Join_F_VOTE_DATE', dx=600, dy=-1650)
fmw.clone_transformer('FeatureJoiner', 'Join_F_VOTE_DEP', dx=900, dy=-1650)
fmw.clone_transformer('Counter', 'Counter_F_VOTE', dx=1200, dy=-1650)
fmw.clone_transformer('AttributeManager', 'Attr_F_VOTE', dx=1500, dy=-1650)

# Helper to link safely if IDs exist
def link(s_id, s_port, t_id, t_port='fi 0 '):
    if s_id and t_id:
        fmw.add_link(s_id, s_port, t_id, t_port)

# --- Wire D_GROUPE ---
link(src_id('GROUPE'), '-1', fmw.transformer_id('Counter_D_GROUPE'), 'fi 0 ')
link(fmw.transformer_id('Counter_D_GROUPE'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_D_GROUPE'), 'fi 0 ')
link(fmw.transformer_id('Creator_D_GROUPE_0'), 'fo 0 CREATED', fmw.transformer_id('Attr_D_GROUPE'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_GROUPE'), 'fo 0 OUTPUT', dst_id('D_GROUPE'), '-1')

# --- Wire D_DEPUTE ---
link(src_id('DEPUTE'), '-1', fmw.transformer_id('Counter_D_DEPUTE'), 'fi 0 ')
link(fmw.transformer_id('Counter_D_DEPUTE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_D_DEPUTE_GROUPE'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_GROUPE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_D_DEPUTE_GROUPE'), 'fi 1 ')
link(fmw.transformer_id('Join_D_DEPUTE_GROUPE'), 'fo 0 JOINED', fmw.transformer_id('Attr_D_DEPUTE'), 'fi 0 ')
link(fmw.transformer_id('Creator_D_DEPUTE_0'), 'fo 0 CREATED', fmw.transformer_id('Attr_D_DEPUTE'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DEPUTE'), 'fo 0 OUTPUT', dst_id('D_DEPUTE'), '-1')

# --- Wire D_DATE_HEURE ---
link(src_id('SEANCE'), '-1', fmw.transformer_id('Dup_D_DATE'), 'fi 0 ')
link(fmw.transformer_id('Dup_D_DATE'), 'fo 0 UNIQUE', fmw.transformer_id('DateConv_D_DATE'), 'fi 0 ')
link(fmw.transformer_id('DateConv_D_DATE'), 'fo 0 OUTPUT', fmw.transformer_id('Counter_D_DATE'), 'fi 0 ')
link(fmw.transformer_id('Counter_D_DATE'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_D_DATE'), 'fi 0 ')
link(fmw.transformer_id('Creator_D_DATE_0'), 'fo 0 CREATED', fmw.transformer_id('Attr_D_DATE'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DATE'), 'fo 0 OUTPUT', dst_id('D_DATE_HEURE'), '-1')

# --- Wire F_INTERVENTION ---
link(src_id('INTERVENTION'), '-1', fmw.transformer_id('Join_F_INT_DATE'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DATE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INT_DATE'), 'fi 1 ')
link(fmw.transformer_id('Join_F_INT_DATE'), 'fo 0 JOINED', fmw.transformer_id('Join_F_INT_DEP'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DEPUTE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INT_DEP'), 'fi 1 ')
link(fmw.transformer_id('Join_F_INT_DEP'), 'fo 0 JOINED', fmw.transformer_id('Counter_F_INT'), 'fi 0 ')
link(fmw.transformer_id('Counter_F_INT'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_F_INT'), 'fi 0 ')
link(fmw.transformer_id('Attr_F_INT'), 'fo 0 OUTPUT', dst_id('F_INTERVENTION'), '-1')

# --- Wire F_INTERRUPTION ---
link(src_id('INTERVENTION'), '-1', fmw.transformer_id('Sorter_F_INTERR'), 'fi 0 ')
link(fmw.transformer_id('Sorter_F_INTERR'), 'fo 0 SORTED', fmw.transformer_id('Attr_F_INTERR_Adj'), 'fi 0 ')
link(fmw.transformer_id('Attr_F_INTERR_Adj'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INTERR_DATE'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DATE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INTERR_DATE'), 'fi 1 ')
link(fmw.transformer_id('Join_F_INTERR_DATE'), 'fo 0 JOINED', fmw.transformer_id('Join_F_INTERR_DEP1'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DEPUTE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INTERR_DEP1'), 'fi 1 ')
link(fmw.transformer_id('Join_F_INTERR_DEP1'), 'fo 0 JOINED', fmw.transformer_id('Join_F_INTERR_DEP2'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DEPUTE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INTERR_DEP2'), 'fi 1 ')
link(fmw.transformer_id('Join_F_INTERR_DEP2'), 'fo 0 JOINED', fmw.transformer_id('Counter_F_INTERR'), 'fi 0 ')
link(fmw.transformer_id('Counter_F_INTERR'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_F_INTERR'), 'fi 0 ')
link(fmw.transformer_id('Attr_F_INTERR'), 'fo 0 OUTPUT', dst_id('F_INTERRUPTION'), '-1')

# --- Wire F_VOTE ---
link(src_id('VOTE'), '-1', fmw.transformer_id('Join_F_VOTE_SCRUTIN'), 'fi 0 ')
link(src_id('SCRUTIN'), '-1', fmw.transformer_id('Join_F_VOTE_SCRUTIN'), 'fi 1 ')
link(fmw.transformer_id('Join_F_VOTE_SCRUTIN'), 'fo 0 JOINED', fmw.transformer_id('Test_F_VOTE_RULES'), 'fi 0 ')
link(fmw.transformer_id('Test_F_VOTE_RULES'), 'fo 0 <lt>UNFILTERED<gt>', dst_id('REJET_GOLD'), '-1')
link(fmw.transformer_id('Join_F_VOTE_DATE'), 'fo 0 JOINED', fmw.transformer_id('Join_F_VOTE_DEP'), 'fi 0 ')
link(fmw.transformer_id('Attr_D_DEPUTE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_VOTE_DEP'), 'fi 1 ')
link(fmw.transformer_id('Join_F_VOTE_DEP'), 'fo 0 JOINED', fmw.transformer_id('Counter_F_VOTE'), 'fi 0 ')
link(fmw.transformer_id('Counter_F_VOTE'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_F_VOTE'), 'fi 0 ')
link(fmw.transformer_id('Attr_F_VOTE'), 'fo 0 OUTPUT', dst_id('F_VOTE'), '-1')

# --- Rule D30: Connect all <REJECTED> ports to REJET_GOLD ---
rejet_id = dst_id('REJET_GOLD')
if rejet_id:
    for xf in ['DateConv_D_DATE']:
        link(fmw.transformer_id(xf), 'fo 0 <REJECTED>', rejet_id, '-1')
    for fj in [
        'Join_D_DEPUTE_GROUPE', 'Join_F_INT_DATE', 'Join_F_INT_DEP',
        'Join_F_INTERR_DATE', 'Join_F_INTERR_DEP1', 'Join_F_INTERR_DEP2',
        'Join_F_VOTE_SCRUTIN', 'Join_F_VOTE_DATE', 'Join_F_VOTE_DEP'
    ]:
        link(fmw.transformer_id(fj), 'fo 0 <REJECTED>', rejet_id, '-1')

fmw.save('fme/03_gold.fmw')
print('Successfully built fme/03_gold.fmw')
