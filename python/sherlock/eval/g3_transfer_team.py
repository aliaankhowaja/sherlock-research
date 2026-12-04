"""LangGraph runtime implementation, separate from full-execution gold.

Loaded by path in a fresh ReplayAPI process with frozen case/reference JSON.
"""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime

case=json.loads(Path(os.environ['SHERLOCK_TRANSFER_CASE']).read_text())
reference=json.loads(Path(os.environ['SHERLOCK_TRANSFER_REFERENCE']).read_text())

@dataclass
class Context:
    faults:list[str]=field(default_factory=list)
    restored:list[str]=field(default_factory=list)
    operator:str='configuration'

State=TypedDict('State', {'input_value':int,'e0':object,'e1':object,'e2':object,'e3':object,'e4':object,'e5':object,'irrelevant':int,'final_output':str},total=False)


def node(name):
    def run(state, runtime:Runtime[Context]):
        ctx=runtime.context
        if name=='irrelevant':return {name:99}
        index=int(name[1:]);param=case['parameters'][index]
        if case['family']=='parallel_join':
            value=param['price']*param['quantity']+param['offset']
        elif case['family']=='sequential_transform':
            value=state['input_value'] if index==0 else state['e'+str(index-1)]
            value=value*param['multiplier']+param['offset']
        else:
            # Local structured-data request, exact SKU lookup.
            catalog={p['sku']:p['price'] for p in case['parameters']}
            request={'sku':param['sku']}
            value={'sku':request['sku'],'subtotal':catalog[request['sku']]*param['quantity']}
        if name in ctx.faults:
            if isinstance(value,dict):
                value['subtotal']=value['subtotal']+1 if case['fault_mechanism']=='offset_plus_one' else 0
            else:value=value+1 if case['fault_mechanism']=='offset_plus_one' else 0
        if ctx.operator=='message' and name in ctx.restored:value=reference['events'][name]
        return {name:value}
    return run


def output(state):
    n=len(case['parameters'])
    if case['family']=='sequential_transform':answer=state['e'+str(n-1)]
    elif case['family']=='structured_invoice':answer=sum(state['e'+str(i)]['subtotal'] for i in range(n))
    else:answer=sum(state['e'+str(i)] for i in range(n))
    return {'final_output':str(answer)}

builder=StateGraph(State,context_schema=Context)
for name in case['candidates']:builder.add_node(name,node(name))
builder.add_node('out',output)
if case['family']=='sequential_transform':
    order=case['candidates']
    builder.add_edge(START,order[0])
    for a,b in zip(order,order[1:]):builder.add_edge(a,b)
    builder.add_edge(order[-1],'out')
else:
    for name in case['candidates']:builder.add_edge(START,name)
    builder.add_edge(case['candidates'],'out')
builder.add_edge('out',END)
graph=builder.compile()
