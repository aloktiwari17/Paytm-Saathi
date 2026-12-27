"""Synthetic transitions only. Never execute application tools."""
from copy import deepcopy
from policy import render,reward

class Episode:
    def __init__(self,row):
        self.row=deepcopy(row)
        self.history=[]
        self.failed=False

    def step(self,action):
        state=self.row['state']
        plan=self.row['oracle']
        truth=self.row['truth']
        value=reward(self.row,action)
        self.history.append((action,value))
        if value<0:
            self.failed=True
            return
        result=render(state,action)
        plan.remove(action)
        state['known'].append(action)
        if action=='urgent':state['guidance_shown']=True
        if action=='offer':
            state['facts'].update(total=truth['total'],due=truth['due'])
        if action in truth:state['facts'][action]=truth[action]
        if action=='clarify':state.pop('conflict',None)
        if action=='review' and state['domain']=='loan':state['confirmed']=True
        if action=='calculate':
            available=truth['cash']-truth['income']*state['days_off']
            result['shortfall']=max(0,truth['emi']-available)
        return result

    def rollout(self,choose):
        while self.row['oracle'] and not self.failed:
            self.step(choose(deepcopy(self.row['state'])))
        return dict(completed=not self.failed,turns=len(self.history),
                    mean_reward=sum(v for _,v in self.history)/len(self.history))
