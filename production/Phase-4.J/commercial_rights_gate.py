"""Offline evidence gate. Never grants authority or executes acquired code."""
import argparse, base64, hashlib, json, re
from pathlib import Path
import prepare as p
import cli_scope
EXPECTED = [
  [
    "leejet/stable-diffusion.cpp",
    "95bb623c301d6d7ececcc70c474bec8958afe36f",
    "thirdparty/oniguruma/COPYING",
    "cd10bd8456793ef1eef23b7976e75dfef9cffae8",
    "0dff717fb611b9c9bd9776a5df9c4e029030f8dbc023b77f3678cf495495b933",
    1366
  ],
  [
    "leejet/stable-diffusion.cpp",
    "95bb623c301d6d7ececcc70c474bec8958afe36f",
    "thirdparty/utf8proc/LICENSE.md",
    "d5c535e7ed5ac37d33fd4913f90d6252fd3c3d97",
    "767edbcafb23016d7f203aaf2cbdef5690ad58bcede52ee241427dcb816cd644",
    5218
  ],
  [
    "leejet/stable-diffusion.cpp",
    "95bb623c301d6d7ececcc70c474bec8958afe36f",
    "thirdparty/oniguruma/README.md",
    "308bc75e3c8651cbcca65a9b45a2a8fce4bf61d9",
    "3b94cde7a165188daa247821826c5bb5a4afa87398d9449db1f8b0aeecfadbe0",
    2876
  ],
  [
    "leejet/stable-diffusion.cpp",
    "95bb623c301d6d7ececcc70c474bec8958afe36f",
    "thirdparty/utf8proc/README.md",
    "9ce841e2cf57324f6b0a9b93034c07ff29fb233b",
    "dbd2269962dee3619911f09027f03d97df502eaaa1b5aa0ab133c53bb9feff89",
    2207
  ],
  [
    "leejet/stable-diffusion.cpp",
    "95bb623c301d6d7ececcc70c474bec8958afe36f",
    "examples/server/CMakeLists.txt",
    "9345ac2fcca16c8409b24eb926223ee8d7188f86",
    "a48c427ac6530fd1eab822d59f751cc251a7d9b85f5bbbd7e4dabfeb0a3f904f",
    4049
  ],
  [
    "leejet/sdcpp-webui",
    "0c27f95a38c89bb601d6b1f0d70717a63c48a71e",
    "LICENSE",
    "bd766634e0fa3bfdeb1c9391bb190a01a80b7bfa",
    "284389c9a1f1feb68465505dbb13f41147687254b2aa62ef5d138a62cfb5bb08",
    1063
  ],
  [
    "leejet/sdcpp-webui",
    "0c27f95a38c89bb601d6b1f0d70717a63c48a71e",
    "package.json",
    "b46e7d41da42f3aeca1ad52b3d46f39cc24d7a4e",
    "9be96db44606ad480d5954f28213374a7cca591742060b785eb67decdab0c77d",
    689
  ],
  [
    "leejet/sdcpp-webui",
    "0c27f95a38c89bb601d6b1f0d70717a63c48a71e",
    "pnpm-lock.yaml",
    "5f8bf4607f6b158db8966ebfc54015a74930c830",
    "e21f1035a4b852cbadb42f41aa5f402ba6c3199258e2ac7011b634bbdfe810c6",
    25690
  ],
  [
    "kkos/oniguruma",
    "4ef89209a239c1aea328cf13c05a2807e5c146d1",
    "COPYING",
    "ee4d7cf05501ee338de85b1e92df869c1e8d5bbf",
    "70ba5469ea0bab6e18a32d7009068f996503168d27be57747e08da34337ff26f",
    1340
  ],
  [
    "JuliaStrings/utf8proc",
    "a1b99daa2a3393884220264c927a48ba1251a9c6",
    "LICENSE.md",
    "f18b1f3abdcb55e82ecdd84f476e7f366b00183b",
    "3b510150d34f248a221bb88e1d811238d6c6c18b51231822c42974c39bb07256",
    5125
  ],
  [
    "nlohmann/json",
    "bc889afb4c5bf1c0d8ee29ef35eaaf4c8bef8a5d",
    "LICENSE.MIT",
    "1c1f7a690d815db3a79ea3d4c9138a497e2e7702",
    "86b998c792894ccb911a1cb7994f7a9652894e7a094c0b5e45be2f553f45cf14",
    1076
  ],
  [
    "yhirose/cpp-httplib",
    "adf58bf474fac638160592d6c3f67da4ebc7df20",
    "LICENSE",
    "3e5ed359a2bb16f52c383745c25f14bb7a81c9e4",
    "4b45cbe16d7b71b89ae6127e26e0d90a029198ca5e958ad8e3d0b8bbed364d8b",
    1075
  ],
  [
    "google/sentencepiece",
    "17d7580d6407802f85855d2cc9190634e2c95624",
    "third_party/darts_clone/LICENSE",
    "28203b3b2d937ad240a79425d6ffe15001d2a298",
    "155f59997298ee336602c49f9c1110f268ac394ca2197eb02647a3555935ad52",
    1481
  ],
  [
    "kuba--/zip",
    "2ea4541ace45b30ba3f6ed029a34efa0f05c14d0",
    "LICENSE.txt",
    "a29f3653df3fb9ec1e509fe8ce86231bef25b6cf",
    "6c1643ab0353b42030e903654fdb3845570b741da5ffafcaf9d305e8ec79a4a0",
    1064
  ]
]
RUNTIME = "95bb623c301d6d7ececcc70c474bec8958afe36f"
MODEL = "6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa"
def verify_raw(doc):
    p.require(doc["scope"]=="raw_source_evidence_not_clearance","evidence scope")
    expected={tuple(x[:3]):tuple(x[3:]) for x in EXPECTED}
    out={}
    for row in doc["files"]:
        key=tuple(row[k] for k in ("repo","revision","path"))
        p.require(key in expected and key not in out,"unexpected or duplicate source")
        raw=base64.b64decode(row["base64"],validate=True)
        digest=hashlib.sha256(raw).hexdigest()
        blob=hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
        p.require((blob,digest,len(raw))==expected[key],"pinned raw source bytes changed: "+str(key))
        p.require((row["git_blob"],row["sha256"],row["bytes"])==expected[key],"source metadata changed")
        out[key]=raw
    p.require(set(out)==set(expected),"missing source evidence")
    return out
def frontend_inventory(data):
    r="leejet/sdcpp-webui"; rev="0c27f95a38c89bb601d6b1f0d70717a63c48a71e"
    manifest=json.loads(data[(r,rev,"package.json")])
    lock=data[(r,rev,"pnpm-lock.yaml")].decode("utf-8")
    p.require(lock.startswith("lockfileVersion: '9.0'"),"lock version")
    # Only read top-level package keys within the pinned v9 packages section.
    section=lock.split("\npackages:\n",1)[1].split("\nsnapshots:\n",1)[0]
    names=[]
    for line in section.splitlines():
        m=re.fullmatch(r"  ('[^']+'|[^ :][^:]*):",line)
        if m:
            v=m[1].strip("'")
            name,sep,version=v.rpartition("@")
            p.require(bool(name and sep and version),"invalid package key")
            names.append({"name":name,"version":version})
    p.require(len(names)==len({(x["name"],x["version"]) for x in names}) and len(names)>4,"lock inventory")
    direct=manifest["dependencies"]
    p.require(set(direct)=={"@codemirror/commands","@codemirror/state","@codemirror/view","vue"},"frontend direct dependencies")
    p.require(all(any(x["name"]==n for x in names) for n in direct),"unbound frontend package")
    return {"direct":direct,"locked_packages":names,"count":len(names),"license_inventory_complete":False,"server_execution_authorized":False,"note":"Lockfile inventory, not shipped frontend SBOM; build-only and platform optional entries are included."}
def verify_frontend_closure(data, inventory):
    r="leejet/sdcpp-webui"; rev="0c27f95a38c89bb601d6b1f0d70717a63c48a71e"
    lock=data[(r,rev,"pnpm-lock.yaml")]
    p.require(inventory["revision"]==rev and inventory["lockfile_sha256"]==hashlib.sha256(lock).hexdigest(),"frontend lock binding")
    graph={}; node=None; deps=False
    for line in lock.decode("utf-8").split("\nsnapshots:\n",1)[1].splitlines():
        m=re.fullmatch(r"  (\S.*?):(?: \{\})?",line)
        if m:
            node=m[1].strip("'")
            p.require(node not in graph,"duplicate snapshot")
            graph[node]=[];deps=False
        elif re.match(r"    \S",line):
            deps=line in ("    dependencies:","    optionalDependencies:")
        elif deps:
            m=re.fullmatch(r"      (\S.*?): (.+)",line)
            if m:graph[node].append(m[1].strip("'")+"@"+m[2].strip("'"))
    roots=["@codemirror/commands@6.11.1","@codemirror/state@6.7.6","@codemirror/view@6.43.15","vue@3.5.32(typescript@5.9.3)"]
    p.require(inventory["roots"]==roots,"frontend roots")
    seen=set();todo=roots[:]
    while todo:
        n=todo.pop()
        if n in seen:continue
        p.require(n in graph,"missing snapshot "+n)
        seen.add(n);todo.extend(graph[n])
    expected=[{"snapshot":n,"package":n.split("(")[0],"dependencies":graph[n]} for n in sorted(seen)]
    p.require(inventory["dependency_closure"]==expected and inventory["non_closure_snapshots"]==sorted(set(graph)-seen),"frontend closure mismatch")
    p.require(len(seen)==36 and len(graph)==91,"frontend exact counts")
    for k in ("actual_embedded_payload_verified","server_execution_authorized","redistribution_authorized","commercial_clearance"):
        p.require(inventory[k] is False,"frontend authority escalation")
    return {"closure_count":len(seen),"other_snapshots":len(graph)-len(seen),"license_inventory_complete":False}
REFERENCE_RIGHTS={"scope":"commercial_use_of_204_locked_film_reference_images","confirmed":True,"approval_date":"2026-12-04","asset_count":204,"registry_path":"production/Phase-3.A/asset-registry.json","registry_git_blob":"590a103dbcf10c0fae0f10b43a330367a604670e","basis":"explicit_owner_confirmation","independently_verified_legal_title":False}
def verify_reference_rights(record):
    p.require(record==REFERENCE_RIGHTS and all(type(record[k]) is type(v) for k,v in REFERENCE_RIGHTS.items()),"reference rights approval scope")
    raw=(p.ROOT/REFERENCE_RIGHTS["registry_path"]).read_bytes().replace(b"\r\n",b"\n")
    blob=hashlib.sha1(("blob "+str(len(raw))+"\x00").encode()+raw).hexdigest()
    p.require(blob==REFERENCE_RIGHTS["registry_git_blob"],"approved reference registry changed")
    rows=json.loads(raw)
    p.require(len(rows)==len({r["id"] for r in rows})==len({r["path"] for r in rows})==204,"reference registry counts")
    p.require(all(re.fullmatch(r"[0-9a-f]{64}",r["sha256"]) for r in rows),"reference hash schema")
    return {"owner_confirmed":True,"asset_count":204,"registry_git_blob":blob,"independently_verified_legal_title":False}

MODEL_ACCEPTANCE={"scope":"internal_fictional_film_only","accepted":True,"approval_date":"2026-12-04","checkpoint_sha256":"6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa","revision":"f03de327dd89b501a01da37fc5240cf4fdba85a1","license":"CreativeML OpenRAIL-M","license_sha256":"be351ebe7ac01bcdbb018639aadcfd38f136b7dc3f2a3d4d3a24db51d1b210ef","original_publisher_authenticated":False,"mirror_provenance_limit_accepted":True,"license_conditions_accepted":True}
def verify_model_acceptance(record, model):
    p.require(isinstance(record,dict) and record==MODEL_ACCEPTANCE and all(type(record[k]) is type(v) for k,v in MODEL_ACCEPTANCE.items()),"model acceptance scope")
    p.require(record["checkpoint_sha256"]==model["sha256"] and record["revision"]==model["revision"] and record["license"]==model["license"] and record["license_sha256"]==model["license_sha256"],"model acceptance binding")
    p.require(model["original_publisher_authenticated"] is False and model["mirror_nonaffiliation"] is True and model["model_card_research_intent"] is True,"model provenance limitations")
    return {"owner_accepted":True,"original_publisher_authenticated":False,"checkpoint_download_verified":False}

def audit(raw, provenance, static):
    data=verify_raw(raw)
    scope=cli_scope.approval()
    model=provenance["model"]
    p.require(model["sha256"]==MODEL==model["corroborating_sha256"] and model["bytes"]==4265146304,"model provenance binding")
    p.require(model["revision"]=="f03de327dd89b501a01da37fc5240cf4fdba85a1" and model["corroborating_revision"]=="c36740b77a55ec396ace7c8c26589cdf2b4bc3da" and model["corroborating_size_bytes"]==4265146304 and model["original_publisher_authenticated"] is False,"model origin claim")
    reference_rights=verify_reference_rights(provenance["owner_reference_rights"])
    model_acceptance=verify_model_acceptance(provenance["owner_commercial_use_acceptance"],model)
    p.require(static["uat"]=={"passed":15,"total":15,"scope":"static audit tooling only"} and static["windows_prerequisites"]["presence_pass"] is True,"static acceptance")
    p.require(static["windows_prerequisites"]["actual_load_test"] is False,"unverified runtime load")
    for doc in (provenance,static):
        p.require(doc["commercial_clearance"] is False and doc["model_download_authorized"] is False and doc["inference_authorized"] is False and doc["render_authorized"] is False and doc["blocked"]==460,"authority escalation")
    onig=data[("leejet/stable-diffusion.cpp",RUNTIME,"thirdparty/oniguruma/COPYING")].replace(b"\r\n",b"\n")
    onig_up=data[("kkos/oniguruma","4ef89209a239c1aea328cf13c05a2807e5c146d1","COPYING")].replace(b"\r\n",b"\n")
    utf=data[("leejet/stable-diffusion.cpp",RUNTIME,"thirdparty/utf8proc/LICENSE.md")].replace(b"\r\n",b"\n")
    utf_up=data[("JuliaStrings/utf8proc","a1b99daa2a3393884220264c927a48ba1251a9c6","LICENSE.md")].replace(b"\r\n",b"\n")
    return {"raw_verified":len(data),"normalized_upstream_matches":{"oniguruma":onig==onig_up,"utf8proc":utf==utf_up},"frontend":{**frontend_inventory(data),**verify_frontend_closure(data,p.load(p.HERE/"frontend-dependency-inventory.json"))},"model_digest_corroborated":True,"reference_rights":reference_rights,"model_acceptance":model_acceptance,"owner_cli_scope_approved":scope["internal_film_workflow_only"],"server_execution_authorized":False,"redistribution_authorized":False,"blockers":["remaining exact ZIP/Darts source lineage and header notices","frontend root licenses accepted; supplementary notices and shared binary embedded payload not fully verified; server excluded from planned installation","static/dynamic component inclusion and license obligations","separate A2 approval"],"commercial_clearance":False,"installation_ready":False,"extraction_authorized":False,"installation_authorized":False,"executable_launch_authorized":False,"model_download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}
def audit_a2_native():
    """Narrow internal CLI smoke assessment, not production or redistribution clearance."""
    doc=p.load(p.HERE/"A2-NATIVE-NOTICES.json")
    expected=[
        ("leejet/stable-diffusion.cpp",RUNTIME,"LICENSE","b53fa08f515cb5a6fff7b9fd8fcd0961a4b80df29d74372d25e1f9171aa042ee"),
        ("leejet/ggml","a30080c041b263044264b4dac3d043b3cdf6653b","LICENSE","94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d"),
        ("webmproject/libwebp","0c9546f7efc61eac7f79ae115c3f99c91c21c443","COPYING","5aec868f669e384a22372a4e8a1a6cd7d44c64cd451f960ca69cc170d1e13acf"),
        ("webmproject/libwebp","0c9546f7efc61eac7f79ae115c3f99c91c21c443","PATENTS","cc3273e0694ea5896145e0677699b53471b03ea43021ddc50e7923fbb9f5023c"),
        ("webmproject/libwebm","5bf12267eea773a32fcf4949de52b0add158a8d5","LICENSE.TXT","5aec868f669e384a22372a4e8a1a6cd7d44c64cd451f960ca69cc170d1e13acf"),
        ("webmproject/libwebm","5bf12267eea773a32fcf4949de52b0add158a8d5","PATENTS.TXT","cc3273e0694ea5896145e0677699b53471b03ea43021ddc50e7923fbb9f5023c"),
    ]
    p.require(doc["scope"]=="pinned_native_license_and_patent_texts" and doc["commercial_clearance"] is False and doc["blocked"]==460,"native notice scope")
    p.require(len(doc["files"])==len(expected),"native notice count")
    for r,e in zip(doc["files"],expected):
        raw=base64.b64decode(r["base64"],validate=True)
        p.require(tuple(r[k] for k in ("repo","revision","path","sha256"))==e and hashlib.sha256(raw).hexdigest()==e[3],"native notice identity")
        p.require(hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==r["git_blob"],"native notice blob")
    source=p.load(p.HERE/"CLI-NATIVE-SOURCE-REVIEW.json")
    expected_source={"CMakeLists.txt":"858ac8dfd5fe5b447e79dc12edefc9c15326b12a","examples/cli/CMakeLists.txt":"5f8abc3a8a0b8eeeb35ff8a369a4b0c6399da6d4","examples/server/CMakeLists.txt":"9345ac2fcca16c8409b24eb926223ee8d7188f86","thirdparty/CMakeLists.txt":"84f0fceb07ad682e136aa266a11413072e2b11a2","thirdparty/README.md":"51765b0a8d32061f3e477108728494ef11710df8"}
    p.require(source["revision"]==RUNTIME and len(source["source_files"])==5 and source["commercial_clearance"] is False,"native target scope")
    seen={}
    for r in source["source_files"]:
        raw=base64.b64decode(r["base64"],validate=True)
        name=r["path"]
        p.require(name not in seen and hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==r["git_blob"]==expected_source[name],"native target blob")
        seen[name]=raw.decode("utf-8")
    p.require(set(seen)==set(expected_source),"native target coverage")
    p.require("PRIVATE stable-diffusion zip" in seen["examples/cli/CMakeLists.txt"] and "PRIVATE HAVE_INDEX_HTML" in seen["examples/server/CMakeLists.txt"],"CLI/server target separation")
    p.require("PRIVATE onig sd-utf8proc" in seen["CMakeLists.txt"] and "$<TARGET_OBJECTS:zip>" in seen["CMakeLists.txt"],"native object obligations")
    subset=p.load(p.HERE/"CLI-SUBSET-ACCEPTANCE.json")
    cli_scope.verify_accepted_inventory(subset["planned_files"]+subset["excluded_files"])
    p.require(subset["verified_report"]["excluded_imports"]==0 and subset["verified_report"]["normalized_notice_matches"]==4,"accepted static scope")
    return {"scope":"internal_cpu_cli_install_and_help_version_only","native_notice_count":6,"target_file_count":5,"known_license_notices_retained":True,"full_binary_sbom_verified":False,"exact_modified_source_ancestry_verified":False,"commercial_clearance":False,"model_download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}

def main():
    p.validate_registry(p.load(p.HERE/"model-registry.json"))
    print(json.dumps(audit(*[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")]),indent=2))
if __name__=="__main__":main()
