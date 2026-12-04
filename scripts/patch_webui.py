#!/usr/bin/env python3
"""Aggiunge la card "Remote Shell (Telnet / SSH)" alla pagina Amministrazione (chunk Vite compilato).
uso: python patch_webui.py <chunk .js[.gz] originale> <uscita .js.gz>
Il profilo (1.4.3 o 1.5.1) si sceglie dai punti di aggancio: ognuno deve comparire una volta sola,
altrimenti si ferma (firmware diverso = da rivedere)."""
import gzip
import sys

# Componente scritto una volta, con «nome» al posto degli import minificati del chunk (diversi per versione).
# Le variabili locali hanno nomi che non coincidono con nessun import (ls*, n f m p g C P V h A F R).
# Vue: i figli dinamici vogliono patchFlag 8 + elenco props, i rami condizionali sono blocchi (open(),block(...)),
# come li genera il compilatore; altrimenti non si aggiornano.
# Si inserisce dentro la lista "const ...,X=def(...),index=def(...)": niente "const" iniziale.
COMPONENT = r'''LsUrl="admin/lan_shell?form=settings",LsKeyRe=/^(ssh-rsa|ssh-dss|ecdsa-sha2-nistp(256|384|521)) [A-Za-z0-9+/]+=*( .*)?$/,LsReserved=[53,80,443,20001],LanShell=«def»({__name:"LanShell",setup(lsP,{expose:lsExp}){
const lsS=«reactive»({telnet:!1,ssh:!1,port:"22",pwauth:!1,pwset:!1,password:"",keys:""}),lsForm=«ref»(),{isChanged:lsCh,updateSnapshot:lsSnap}=«useSingleSave»(lsS);
function lsKeys(){return lsS.keys.split(/\r?\n/).map(n=>n.trim()).filter(Boolean)}
async function lsLoad(){const n=await «api».read(LsUrl,{preventError:!0});lsSnap({telnet:«on2b»(n.telnet),ssh:«on2b»(n.ssh),port:String(n.ssh_port||"22"),pwauth:«on2b»(n.ssh_password),pwset:n.ssh_password_set==="yes",password:"",keys:n.ssh_keys||""})}
«onMounted»(lsLoad);
async function lsVal(){var n;const f={};if(lsS.ssh){const p=Number(lsS.port);(!Number.isInteger(p)||p<1||p>65535||LsReserved.includes(p)||p===23&&lsS.telnet)&&(f.port="Invalid port: 1-65535, not 23 (telnet), 53, 80, 443, 20001");lsS.password&&(lsS.password.length<8||lsS.password.length>64)&&(f.password="Password: 8-64 characters");lsS.pwauth&&!lsS.pwset&&!lsS.password&&(f.password="Set a root password");const g=lsKeys().filter(m=>!LsKeyRe.test(m));g.length?f.keys="Unsupported key: "+g[0].slice(0,24)+"... (RSA, DSA or ECDSA only, no ed25519)":!lsS.pwauth&&!lsKeys().length&&(f.keys="Add a key or enable password authentication")}await((n=lsForm.value)==null?void 0:n.validate(()=>Object.keys(f).length?f:!0))}
async function lsSub(){const n={telnet:«b2on»(lsS.telnet),ssh:«b2on»(lsS.ssh)};lsS.ssh&&Object.assign(n,{ssh_port:String(lsS.port),ssh_password:«b2on»(lsS.pwauth),ssh_new_password:lsS.pwauth?lsS.password:"",ssh_keys:lsKeys().join("\n")});await «api».write(LsUrl,n,{preventSuccess:!0});await lsLoad()}
lsExp({isChanged:lsCh,handleValidate:lsVal,handleSubmit:lsSub});
return(n,f)=>{const C=«resolve»("su-checkbox"),P=«resolve»("su-form-item"),V=«resolve»("su-input"),h=«resolve»("su-password"),A=«resolve»("su-textarea"),F=«resolve»("su-form"),R=«resolve»("su-card");
return «open»(),«block»(R,{title:"Remote Shell (Telnet / SSH)",instruction:"Root shell, reachable from the LAN only. Telnet: user root with TP-Link's fixed password. SSH: user root, with keys and/or password."},{default:«ctx»(()=>[«vnode»(F,{ref_key:"formRef",ref:lsForm,model:lsS},{default:«ctx»(()=>[«vnode»(P,{"in-one-row":"",label:"Telnet"},{default:«ctx»(()=>[«vnode»(C,{checked:lsS.telnet,"onUpdate:checked":f[0]||(f[0]=m=>lsS.telnet=m)},{default:«ctx»(()=>[«text»(«tds»(n.$t("common.enabled")),1)]),_:1},8,["checked"])]),_:1}),«vnode»(P,{"in-one-row":"",label:"SSH Server"},{default:«ctx»(()=>[«vnode»(C,{checked:lsS.ssh,"onUpdate:checked":f[1]||(f[1]=m=>lsS.ssh=m)},{default:«ctx»(()=>[«text»(«tds»(n.$t("common.enabled")),1)]),_:1},8,["checked"])]),_:1}),lsS.ssh?(«open»(),«elblock»("div",{key:0,class:"mt-[16px]"},[«vnode»(P,{name:"port",label:"Server Port"},{default:«ctx»(()=>[«vnode»(V,{value:lsS.port,"onUpdate:value":f[2]||(f[2]=m=>lsS.port=m)},null,8,["value"])]),_:1}),«vnode»(P,{"in-one-row":"",label:"Password Authentication"},{default:«ctx»(()=>[«vnode»(C,{checked:lsS.pwauth,"onUpdate:checked":f[3]||(f[3]=m=>lsS.pwauth=m)},{default:«ctx»(()=>[«text»(«tds»(n.$t("common.enabled")),1)]),_:1},8,["checked"])]),_:1}),lsS.pwauth?(«open»(),«block»(P,{key:0,name:"password",label:lsS.pwset?"New Root Password (empty = unchanged)":"Root Password"},{default:«ctx»(()=>[«vnode»(h,{value:lsS.password,"onUpdate:value":f[4]||(f[4]=m=>lsS.password=m)},null,8,["value"])]),_:1},8,["label"])):«comment»("",!0),«vnode»(P,{name:"keys",label:"Authorized Keys"},{default:«ctx»(()=>[«vnode»(A,{value:lsS.keys,rows:4,placeholder:"ssh-rsa AAAA... (one key per line)","onUpdate:value":f[5]||(f[5]=m=>lsS.keys=m)},null,8,["value"])]),_:1})])):«comment»("",!0)]),_:1},8,["model"])]),_:1})}}}),'''

PROFILES = {
    # 1.4.3, index-DCXENalm.js: yt = index della pagina, card remota Ua, nascosta sui satelliti mesh con C.value
    '1.4.3': {
        'names': dict(def_='K', reactive='ae', ref='q', onMounted='z', useSingleSave='te', api='U', on2b='oe',
                      b2on='ce', resolve='c', open='I', block='O', elblock='se', vnode='a', ctx='o', text='G',
                      tds='x', comment='H'),
        'edits': [
            ('yt=K({__name:"index",setup(t){', '«COMPONENT»yt=K({__name:"index",setup(t){'),
            ('const{t:u}=Y(),i=q(),e=q(),r=q(),b=q(),', 'const{t:u}=Y(),i=q(),e=q(),r=q(),b=q(),lsRef=q(),'),
            ('((M=b.value)==null?void 0:M.isChanged)});',
             '((M=b.value)==null?void 0:M.isChanged)||(lsRef.value==null?void 0:lsRef.value.isChanged)});'),
            ('const g=[i.value,e.value,r.value,b.value],', 'const g=[i.value,e.value,r.value,b.value,lsRef.value],'),
            ('(I(),O(Ua,{key:2,ref_key:"remoteRef",ref:b},null,512)):H("",!0)]),',
             '(I(),O(Ua,{key:2,ref_key:"remoteRef",ref:b},null,512)):H("",!0),'
             'C.value?H("",!0):(I(),O(LanShell,{key:3,ref_key:"lanShellRef",ref:lsRef},null,512))]),'),
        ],
    },
    # 1.5.1, index-BmfxdjS1.js: ta = index, card remota aa, nascosta sui satelliti mesh con Y(b) (come la locale)
    '1.5.1': {
        'names': dict(def_='L', reactive='q', ref='I', onMounted='N', useSingleSave='ce', api='l', on2b='b',
                      b2on='w', resolve='H', open='W', block='B', elblock='ae', vnode='J', ctx='G', text='z',
                      tds='Z', comment='X'),
        'edits': [
            ('ta=L({__name:"index",setup(e){', '«COMPONENT»ta=L({__name:"index",setup(e){'),
            ('{t:l}=V(),r=I(),u=I(),d=I(),m=I(),', '{t:l}=V(),r=I(),u=I(),d=I(),m=I(),lsRef=I(),'),
            ('(null==(n=m.value)?void 0:n.isChanged)}))',
             '(null==(n=m.value)?void 0:n.isChanged)||(null==lsRef.value?void 0:lsRef.value.isChanged)}))'),
            ('const e=[r.value,u.value,d.value,m.value],', 'const e=[r.value,u.value,d.value,m.value,lsRef.value],'),
            ('Y(g)?(W(),B(aa,{key:5,ref_key:"remoteRef",ref:m},null,512)):X("",!0)])',
             'Y(g)?(W(),B(aa,{key:5,ref_key:"remoteRef",ref:m},null,512)):X("",!0),'
             'Y(b)?X("",!0):(W(),B(LanShell,{key:6,ref_key:"lanShellRef",ref:lsRef},null,512))])'),
        ],
    },
}


def component(names):
    out = COMPONENT
    for k, v in names.items():
        out = out.replace('«%s»' % k.rstrip('_'), v)
    assert '«' not in out, 'segnaposto non sostituito'
    return out


def patch(src):
    for ver, prof in PROFILES.items():
        edits = prof['edits']
        if all(src.count(old) == 1 for old, _ in edits):
            comp = component(prof['names'])
            for old, new in edits:
                src = src.replace(old, new.replace('«COMPONENT»', comp))
            return ver, src
    counts = {ver: [src.count(o) for o, _ in p['edits']] for ver, p in PROFILES.items()}
    raise SystemExit(f'nessun profilo combacia (occorrenze dei punti di aggancio: {counts})')


if __name__ == '__main__':
    raw = open(sys.argv[1], 'rb').read()
    src = (gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw).decode('utf-8')
    ver, out = patch(src)
    out = out.encode('utf-8')
    open(sys.argv[2], 'wb').write(gzip.compress(out, 9, mtime=0))
    print(f'{sys.argv[2]}: profilo {ver}, {len(out)} byte js')
