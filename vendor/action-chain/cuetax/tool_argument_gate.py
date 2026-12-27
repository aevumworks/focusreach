"""Bounded, offline receipt for independently approved tool argument schema."""
import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator, validators
from referencing import Registry

MAX_BYTES=64*1024
REF=re.compile(r"#/\$defs/([A-Za-z0-9_-]{1,80})\Z")
SINGLE={"items","additionalProperties"}
LIST={"anyOf","allOf","oneOf"}
MAP={"properties","$defs"}
SCALAR={"$schema","title","description","default","type","required","const","enum",
        "minimum","maximum","exclusiveMinimum","exclusiveMaximum","minLength","maxLength",
        "minItems","maxItems","minProperties","maxProperties","$ref"}


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate member")
        result[k]=v
    return result


def decimal_number(text):
    if len(text)>160:raise ValueError("number length")
    n=Decimal(text)
    if not n.is_finite() or abs(n.as_tuple().exponent)>1000 or abs(n.adjusted())>1000:
        raise ValueError("number exponent budget")
    return n


def integer(text):
    if len(text)>160:raise ValueError("integer budget")
    return int(text)


def invalid_constant(_):
    raise ValueError("nonfinite number")


def decode(raw):
    if len(raw)>MAX_BYTES:raise ValueError("JSON byte budget")
    value=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,
                     parse_int=integer,parse_float=decimal_number,parse_constant=invalid_constant)
    stack=[(value,0)];count=0
    while stack:
        x,depth=stack.pop();count+=1
        if count>4096 or depth>24:raise ValueError("JSON tree budget")
        if isinstance(x,dict):
            for k,v in x.items():
                k.encode("utf-8");stack.append((v,depth+1))
        elif isinstance(x,list):stack.extend((v,depth+1) for v in x)
        elif isinstance(x,str):x.encode("utf-8")
    return value


def schema_guard(schema):
    if not isinstance(schema,dict) or schema.get("type")!="object":
        raise ValueError("root object schema required")
    if schema.get("$schema","https://json-schema.org/draft/2020-12/schema")!="https://json-schema.org/draft/2020-12/schema":
        raise ValueError("explicit Draft 2020-12 only")
    refs=[];count=0
    def visit(node,depth,in_definition=False):
        nonlocal count
        count+=1
        if depth>16 or count>512:raise ValueError("schema budget")
        if type(node) is bool:return
        if not isinstance(node,dict) or node.keys()-SCALAR-SINGLE-LIST-MAP:
            raise ValueError("unsupported schema keyword")
        if depth and node.keys()&{"$schema","$defs"}:
            raise ValueError("nested resource declarations not supported")
        if "$ref" in node:
            if in_definition or not isinstance(node["$ref"],str):raise ValueError("chained references unavailable")
            m=REF.fullmatch(node["$ref"])
            if not m:raise ValueError("local simple reference only")
            refs.append(m.group(1))
        for k in SINGLE&node.keys():visit(node[k],depth+1,in_definition)
        for k in LIST&node.keys():
            if not isinstance(node[k],list) or not 1<=len(node[k])<=8:
                raise ValueError("branch budget")
            for x in node[k]:visit(x,depth+1,in_definition)
        for k in MAP&node.keys():
            if not isinstance(node[k],dict) or len(node[k])>128:raise ValueError("schema map budget")
            for x in node[k].values():visit(x,depth+1,in_definition or k=="$defs")
    visit(schema,0)
    if any(ref not in schema.get("$defs",{}) for ref in refs):
        raise ValueError("missing local definition")


def number(_,x):
    return type(x) in (int,Decimal)


def integral(_,x):
    return type(x)==int or type(x)==Decimal and x==x.to_integral_value()


ExactValidator=validators.extend(Draft202012Validator,type_checker=
    Draft202012Validator.TYPE_CHECKER.redefine("number",number).redefine("integer",integral))


def differences(a,b):
    out={"missing":0,"added":0,"changed":0}
    def walk(x,y):
        if isinstance(x,dict) and isinstance(y,dict):
            out["missing"]+=len(x.keys()-y.keys());out["added"]+=len(y.keys()-x.keys())
            for k in x.keys()&y.keys():walk(x[k],y[k])
        elif isinstance(x,list) and isinstance(y,list):
            out["missing"]+=max(0,len(x)-len(y));out["added"]+=max(0,len(y)-len(x))
            for u,v in zip(x,y):walk(u,v)
        elif type(x) in (int,Decimal) and type(y) in (int,Decimal):
            out["changed"]+=int(x!=y)
        else:out["changed"]+=int(type(x)!=type(y) or x!=y)
    walk(a,b)
    return out


def review(schema_raw,arguments_raw,parsed_raw=None,approved_sha256=None):
    schema=decode(schema_raw)
    schema_guard(schema)
    ExactValidator.check_schema(schema)
    digest=hashlib.sha256(schema_raw).hexdigest()
    if approved_sha256 is not None and not re.fullmatch("[0-9a-f]{64}",approved_sha256):
        raise ValueError("invalid approved SHA-256")
    result={"schema_sha256":digest,"schema_pin_matches":None if approved_sha256 is None else digest==approved_sha256,
            "arguments_valid":False,"parsed_valid":None,"differences":None,"matched":False}
    if result["schema_pin_matches"] is False:return result
    validator=ExactValidator(schema,registry=Registry())
    try:args=decode(arguments_raw)
    except (ValueError,UnicodeError,RecursionError,InvalidOperation):return result
    result["arguments_valid"]=isinstance(args,dict) and validator.is_valid(args)
    if not result["arguments_valid"]:return result
    if parsed_raw is not None:
        try:parsed=decode(parsed_raw)
        except (ValueError,UnicodeError,RecursionError,InvalidOperation):
            result["parsed_valid"]=False;return result
        result["parsed_valid"]=isinstance(parsed,dict) and validator.is_valid(parsed)
        result["differences"]=differences(args,parsed)
        result["matched"]=result["parsed_valid"] and not any(result["differences"].values())
    else:result["matched"]=True
    return result


def read(path):
    with path.open("rb") as stream:return stream.read(MAX_BYTES+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("schema",type=Path);p.add_argument("arguments",type=Path)
    p.add_argument("--parsed",type=Path,help="JSON emitted by local parser, before dispatch")
    p.add_argument("--require-schema-sha256")
    a=p.parse_args()
    try:
        result=review(read(a.schema),read(a.arguments),read(a.parsed) if a.parsed else None,a.require_schema_sha256)
    except Exception:
        # Never print raw values, input paths, or schema validation details.
        p.exit(2,"tool argument qualification unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
