import sys
sys.path.insert(0, '.claude/skills/fmw/scripts')
from fmw_edit import Fmw

fmw = Fmw('fme/03_gold.fmw')

# Clone transformers for D_GROUPE
fmw.clone_transformer('Creator', 'Creator_D_GROUPE_0', dx=0, dy=-250)
fmw.clone_transformer('Counter', 'Counter_D_GROUPE', dx=300, dy=-250)
fmw.clone_transformer('AttributeManager', 'Attr_D_GROUPE', dx=600, dy=-250)

# Clone transformers for D_DEPUTE
fmw.clone_transformer('Creator', 'Creator_D_DEPUTE_0', dx=0, dy=-500)
fmw.clone_transformer('Counter', 'Counter_D_DEPUTE', dx=300, dy=-500)
fmw.clone_transformer('FeatureJoiner', 'Join_D_DEPUTE_GROUPE', dx=600, dy=-500)
fmw.clone_transformer('AttributeManager', 'Attr_D_DEPUTE', dx=900, dy=-500)

# Clone transformers for D_DATE_HEURE
fmw.clone_transformer('Creator', 'Creator_D_DATE_0', dx=0, dy=-750)
fmw.clone_transformer('DuplicateFilter', 'Dup_D_DATE', dx=300, dy=-750)
fmw.clone_transformer('DateTimeConverter', 'DateConv_D_DATE', dx=600, dy=-750)
fmw.clone_transformer('Counter', 'Counter_D_DATE', dx=900, dy=-750)
fmw.clone_transformer('AttributeManager', 'Attr_D_DATE', dx=1200, dy=-750)

# Clone transformers for F_INTERVENTION
fmw.clone_transformer('FeatureJoiner', 'Join_F_INT_DATE', dx=0, dy=-1050)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INT_DEP', dx=300, dy=-1050)
fmw.clone_transformer('Counter', 'Counter_F_INT', dx=600, dy=-1050)
fmw.clone_transformer('AttributeManager', 'Attr_F_INT', dx=900, dy=-1050)

# Clone transformers for F_INTERRUPTION
fmw.clone_transformer('Sorter', 'Sorter_F_INTERR', dx=0, dy=-1350)
fmw.clone_transformer('AttributeManager', 'Attr_F_INTERR_Adj', dx=300, dy=-1350)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INTERR_DATE', dx=600, dy=-1350)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INTERR_DEP1', dx=900, dy=-1350)
fmw.clone_transformer('FeatureJoiner', 'Join_F_INTERR_DEP2', dx=1200, dy=-1350)
fmw.clone_transformer('Counter', 'Counter_F_INTERR', dx=1500, dy=-1350)
fmw.clone_transformer('AttributeManager', 'Attr_F_INTERR', dx=1800, dy=-1350)

# Clone transformers for F_VOTE
fmw.clone_transformer('FeatureJoiner', 'Join_F_VOTE_SCRUTIN', dx=0, dy=-1650)
fmw.clone_transformer('TestFilter', 'Test_F_VOTE_RULES', dx=300, dy=-1650)
fmw.clone_transformer('FeatureJoiner', 'Join_F_VOTE_DATE', dx=600, dy=-1650)
fmw.clone_transformer('FeatureJoiner', 'Join_F_VOTE_DEP', dx=900, dy=-1650)
fmw.clone_transformer('Counter', 'Counter_F_VOTE', dx=1200, dy=-1650)
fmw.clone_transformer('AttributeManager', 'Attr_F_VOTE', dx=1500, dy=-1650)

# Wire internal dimension/fact chains
fmw.add_link(fmw.transformer_id('Creator_D_GROUPE_0'), 'fo 0 CREATED', fmw.transformer_id('Attr_D_GROUPE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Counter_D_GROUPE'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_D_GROUPE'), 'fi 0 ')

fmw.add_link(fmw.transformer_id('Creator_D_DEPUTE_0'), 'fo 0 CREATED', fmw.transformer_id('Attr_D_DEPUTE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Counter_D_DEPUTE'), 'fo 0 OUTPUT', fmw.transformer_id('Join_D_DEPUTE_GROUPE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_D_DEPUTE_GROUPE'), 'fo 0 JOINED', fmw.transformer_id('Attr_D_DEPUTE'), 'fi 0 ')

fmw.add_link(fmw.transformer_id('Creator_D_DATE_0'), 'fo 0 CREATED', fmw.transformer_id('Attr_D_DATE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Dup_D_DATE'), 'fo 0 UNIQUE', fmw.transformer_id('DateConv_D_DATE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('DateConv_D_DATE'), 'fo 0 OUTPUT', fmw.transformer_id('Counter_D_DATE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Counter_D_DATE'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_D_DATE'), 'fi 0 ')

fmw.add_link(fmw.transformer_id('Join_F_INT_DATE'), 'fo 0 JOINED', fmw.transformer_id('Join_F_INT_DEP'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_F_INT_DEP'), 'fo 0 JOINED', fmw.transformer_id('Counter_F_INT'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Counter_F_INT'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_F_INT'), 'fi 0 ')

fmw.add_link(fmw.transformer_id('Sorter_F_INTERR'), 'fo 0 SORTED', fmw.transformer_id('Attr_F_INTERR_Adj'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Attr_F_INTERR_Adj'), 'fo 0 OUTPUT', fmw.transformer_id('Join_F_INTERR_DATE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_F_INTERR_DATE'), 'fo 0 JOINED', fmw.transformer_id('Join_F_INTERR_DEP1'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_F_INTERR_DEP1'), 'fo 0 JOINED', fmw.transformer_id('Join_F_INTERR_DEP2'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_F_INTERR_DEP2'), 'fo 0 JOINED', fmw.transformer_id('Counter_F_INTERR'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Counter_F_INTERR'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_F_INTERR'), 'fi 0 ')

fmw.add_link(fmw.transformer_id('Join_F_VOTE_SCRUTIN'), 'fo 0 JOINED', fmw.transformer_id('Test_F_VOTE_RULES'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_F_VOTE_DATE'), 'fo 0 JOINED', fmw.transformer_id('Join_F_VOTE_DEP'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Join_F_VOTE_DEP'), 'fo 0 JOINED', fmw.transformer_id('Counter_F_VOTE'), 'fi 0 ')
fmw.add_link(fmw.transformer_id('Counter_F_VOTE'), 'fo 0 OUTPUT', fmw.transformer_id('Attr_F_VOTE'), 'fi 0 ')

fmw.save('fme/03_gold.fmw')
print("Saved fme/03_gold.fmw")
