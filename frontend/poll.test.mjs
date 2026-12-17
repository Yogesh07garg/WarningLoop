import assert from 'node:assert/strict'
import {mock} from 'node:test'
mock.timers.enable({apis:['Date']})
globalThis.document=Object.assign(new EventTarget(),{hidden:false})
globalThis.window=Object.assign(new EventTarget(),{setTimeout:(fn,delay)=>{next=fn;wait=delay}})
Object.defineProperty(navigator,'onLine',{value:true})
let calls=0,next,wait,success=false
const {poll}=await import('./src/poll.ts')
const cancel=poll(async()=>{calls++;return success},2000)
window.dispatchEvent(new Event('online'))
await Promise.resolve()
assert.equal(calls,1)
assert.equal(wait,4000)
await next()
assert.equal(wait,8000)
success=true
await next()
assert.equal(wait,2000)
document.hidden=true
await next()
assert.equal(calls,3)
document.hidden=false
mock.timers.tick(120001)
await next()
assert.equal(calls,3)
window.dispatchEvent(new Event('keydown'))
await Promise.resolve()
assert.equal(calls,4)
mock.timers.tick(780000)
window.dispatchEvent(new Event('pointerdown'))
await next()
assert.equal(calls,4)
cancel()
console.log('Polling coalesced, backed off, recovered, suspended, resumed and expired')
