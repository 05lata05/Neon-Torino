"""A stand-in for Unreal's `unreal` Python module: just enough to run the editor scripts of unreal/scripts/ without the
editor (tests/test_unreal_scripts.py). Assets, materials and level actors are plain objects kept in memory. It proves that
the scripts run to the end, find their files and change nothing the second time; it cannot prove that the real editor
accepts every property and node name. Unknown names answer with a MagicMock."""
import json
import os
import struct
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
class Obj:
    def __init__(s,name='',path=''): s.__dict__.update(_n=name,_p=path,_props={},_tags={})
    def set_editor_property(s,k,v): s._props[k]=v
    def get_editor_property(s,k): return s._props.get(k)
    def get_name(s): return s._n
    def __getattr__(s,k):
        if k.startswith('__'): raise AttributeError(k)
        return MagicMock()
class Slot:
    def __init__(s,n): s.material_slot_name=n; s.material_interface=None
    def get_editor_property(s,k): return getattr(s,k)
    def set_editor_property(s,k,v): setattr(s,k,v)
class V:
    def __init__(s,x=0,y=0,z=0): s.x,s.y,s.z=x,y,z
    def __sub__(s,o): return V(s.x-o.x,s.y-o.y,s.z-o.z)
    def __eq__(s,o): return (s.x,s.y,s.z)==(o.x,o.y,o.z)
    def length(s): return (s.x**2+s.y**2+s.z**2)**.5
class Rot:
    def __init__(s,roll=0,pitch=0,yaw=0): s.roll,s.pitch,s.yaw=roll,pitch,yaw
class StaticMesh(Obj):
    static_materials=()
    def get_editor_property(s,k): return s._props.setdefault(k,Obj()) if k=='nanite_settings' else s._props.get(k)
    def set_material(s,i,m): s.static_materials[i].material_interface=m
    def get_bounding_box(s):
        b=types.SimpleNamespace(min=V(*s._min),max=V(*s._max)); return b
class Texture(Obj): pass
class Material(Obj): pass
class MIC(Obj):
    def __init__(s,*a): super().__init__(*a); s.__dict__['par']={}
class SMA(Obj):
    def __init__(s,*a):
        super().__init__(*a); s.__dict__.update(label='',folder='',loc=V(),rot=Rot(),comp=types.SimpleNamespace(static_mesh=None)); s.comp.set_static_mesh=lambda m: setattr(s.comp,'static_mesh',m); s.__dict__['static_mesh_component']=s.comp
    def set_actor_label(s,l): s.__dict__['label']=l
    def get_actor_label(s): return s.label
    def set_folder_path(s,f): s.__dict__['folder']=f
    def get_folder_path(s): return s.folder
    def get_actor_location(s): return s.loc
    def get_actor_rotation(s): return s.rot
    def set_actor_location(s,l,*a): s.__dict__['loc']=l
    def set_actor_location_and_rotation(s,l,r,*a): s.__dict__.update(loc=l,rot=r)
    def set_actor_hidden_in_game(s,v): s._props['hidden']=v
    def get_actor_bounds(s,_):
        m=s.comp.static_mesh; return V(*[(a+b)/2 for a,b in zip(m._min,m._max)]),V(*[(b-a)/2 for a,b in zip(m._min,m._max)])
    @staticmethod
    def static_class(): return SMA
u=types.ModuleType('unreal'); A={}; ACT=[]; LOG=[]
class EAL:
    duplicate_asset=staticmethod(lambda a,b:A.setdefault(b,Material(b.rsplit("/",1)[1])))
    does_asset_exist=staticmethod(lambda p:p in A or p.startswith('/Engine') or p.startswith('/Game/Maps'))
    load_asset=staticmethod(lambda p:A.get(p.split('.')[0]))
    get_metadata_tag=staticmethod(lambda a,t:a._tags.get(t,''))
    set_metadata_tag=staticmethod(lambda a,t,v:a._tags.__setitem__(t,v))
    save_loaded_asset=staticmethod(lambda a,b:True)
    save_asset=staticmethod(lambda p:True)
    list_assets=staticmethod(lambda d,recursive=True,include_folder=False:[p+'.'+p.split('/')[-1] for p in A if p.startswith(d+'/')])
    does_directory_exist=staticmethod(lambda d:any(p.startswith(d+'/') for p in A))
    load_blueprint_class=staticmethod(lambda p:object)
class Tools:
    def create_asset(s,n,folder,cls,fac): a=cls(n,folder+'/'+n); A[folder+'/'+n]=a; return a
    def import_asset_tasks(s,tasks):
        for t in tasks:
            fn,dest,n=[t.get_editor_property(k) for k in('filename','destination_path','destination_name')]
            assert os.path.isfile(fn),fn
            if fn.endswith('.glb'):
                with open(fn, "rb") as f: d = f.read()
                L=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+L])
                if len(g['nodes'])==1: g['nodes'][0]['name']=os.path.splitext(os.path.basename(fn))[0]  # as Interchange does
                t.set_editor_property('imported_object_paths',[dest+'/'+nd['name']+'.'+nd['name'] for nd in g['nodes'] if 'mesh' in nd])
                for nd in g['nodes']:
                    if 'mesh' not in nd: continue
                    m=StaticMesh(nd['name']); pr=g['meshes'][nd['mesh']]['primitives']; m.static_materials=[Slot(g['materials'][p['material']]['name']) for p in pr]
                    mn=[min(g['accessors'][p['attributes']['POSITION']]['min'][i] for p in pr)*100 for i in(0,2,1)]; mx=[max(g['accessors'][p['attributes']['POSITION']]['max'][i] for p in pr)*100 for i in(0,2,1)]
                    m._min,m._max=mn,mx; m._props['body_setup']=Obj(); A[dest+'/'+nd['name']]=m
            elif n.startswith('SK_Real_'):  # unreal/scripts/import_people.py
                m=Obj(n); m._props['materials']=[Slot('M_'+n[3:]+'_'+x) for x in ('Body','Head')]; A[dest+'/'+n]=m
            elif fn.endswith('.fbx'):
                m=StaticMesh(n); q=QA[n]; m.static_materials=[Slot(x) for x in q['materials']]; w,dp,h=q['size_blender_m']; m._min=(-dp*50,-w*50,0); m._max=(dp*50,w*50,h*100); A[dest+'/'+n]=m
                assert t.get_editor_property('options')
            else: A[dest+'/'+n]=Texture(n)
QA={}
for f in (ROOT / 'art' / 'qa').glob('*.json'):
    for q in json.loads(f.read_text(encoding='utf-8')):
        QA[q['asset']] = q
CONN=[]
class MEL:
    @staticmethod
    def get_material_instance_scalar_parameter_value(m,k): return m.par.get(k,0.0)
    @staticmethod
    def set_material_instance_scalar_parameter_value(m,k,v): m.par[k]=v
    get_material_instance_texture_parameter_value=staticmethod(lambda m,k:m.par.get(k))
    set_material_instance_texture_parameter_value=staticmethod(lambda m,k,v:m.par.__setitem__(k,v))
    get_material_instance_vector_parameter_value=staticmethod(lambda m,k:m.par.get(k,types.SimpleNamespace(r=0,g=0,b=0)))
    set_material_instance_vector_parameter_value=staticmethod(lambda m,k,v:m.par.__setitem__(k,v))
    set_material_instance_parent=staticmethod(lambda m,p:m._props.__setitem__('parent',p))
    create_material_expression=staticmethod(lambda m,c,x=0,y=0:Obj(str(c)))
    connect_material_expressions=staticmethod(lambda a,o,b,i:CONN.append((a._n,i)) or True)
    connect_material_property=staticmethod(lambda a,o,p:True)
    set_material_usage=staticmethod(lambda m,u:True)
    recompile_material=update_material_instance=delete_all_material_expressions=staticmethod(lambda m:None)
class Sub:
    get_all_level_actors=staticmethod(lambda:[a for a in ACT if not a._props.get('unloaded')])
    @staticmethod
    def spawn_actor_from_class(c,l,r=None):
        a=(SMA if c is u.StaticMeshActor else c)('actor'); 
        if isinstance(a,SMA): a.__dict__.update(loc=l,rot=r or Rot())
        ACT.append(a); return a
    destroy_actor=staticmethod(lambda a:ACT.remove(a))
    load_level=staticmethod(lambda l:True)
    get_simple_collision_count=staticmethod(lambda m:0)
    get_convex_collision_count=staticmethod(lambda m:1)
    set_lods=staticmethod(lambda m,o:3)
    def __getattr__(s,k): return MagicMock()
class PS(Obj):
    def set_actor_location(s,*a):pass
    def set_actor_rotation(s,*a):pass
class LinearColor:
    def __init__(s,r,g,b,a=1): s.r,s.g,s.b=r,g,b
class WP:
    get_actor_descs=staticmethod(lambda:[types.SimpleNamespace(guid=i,label=getattr(a,'label',''),native_class=SMA) for i,a in enumerate(ACT)]); load_actors=staticmethod(lambda g:[ACT[i]._props.pop('unloaded',None) for i in g])
def log(l): return lambda m: LOG.append((l, m))
u.__dict__.update(EditorAssetLibrary=EAL,MaterialEditingLibrary=MEL,StaticMesh=StaticMesh,Material=Material,MaterialInstanceConstant=MIC,StaticMeshActor=SMA,Vector=V,Rotator=Rot,LinearColor=LinearColor,PlayerStart=PS,WorldPartitionBlueprintLibrary=WP,log=log('log'),log_warning=log('WARN'),log_error=log('ERROR'),get_editor_subsystem=lambda c:Sub(),AssetToolsHelpers=types.SimpleNamespace(get_asset_tools=lambda:Tools()),AssetImportTask=Obj)
class FUI(Obj):
    def __init__(s): super().__init__(); s._props.update(static_mesh_import_data=Obj(),skeletal_mesh_import_data=Obj())
u.FbxImportUI=FUI
class CI(Obj): pass
u.CustomInput=u.CustomOutput=CI
u.__getattr__=lambda k: MagicMock(name=k)
sys.modules['unreal']=u
