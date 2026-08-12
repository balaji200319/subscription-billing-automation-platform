import React, { useState } from 'react'
import { post } from '../api'

const BILLING_OPTIONS = ['monthly', 'quarterly', 'yearly']
const VISIBILITY_OPTIONS = ['public', 'private']

export default function PlanCreate(){
  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [price, setPrice] = useState('0')
  const [setupFee, setSetupFee] = useState('0')
  const [billing, setBilling] = useState('monthly')
  const [trialDays, setTrialDays] = useState('0')
  const [visibility, setVisibility] = useState('public')
  const [description, setDescription] = useState('')
  const [active, setActive] = useState(true)
  const [featureLimits, setFeatureLimits] = useState('{}')
  const [addons, setAddons] = useState('[]')
  const [optionalFeatures, setOptionalFeatures] = useState('[]')
  const [msg, setMsg] = useState('')

  async function submit(e: React.FormEvent){
    e.preventDefault()
    setMsg('')
    try{
      const data = {
        name,
        slug,
        price: parseFloat(price),
        setup_fee: parseFloat(setupFee),
        billing_cycle: billing,
        trial_days: parseInt(trialDays, 10) || 0,
        visibility,
        active,
        description,
        feature_limits: JSON.parse(featureLimits || '{}'),
        addons: JSON.parse(addons || '[]'),
        optional_features: JSON.parse(optionalFeatures || '[]'),
      }
      const created = await post('/api/v1/plans', data)
      setMsg('Plan created: ' + (created?.name || 'created'))
      setName('')
      setSlug('')
      setPrice('0')
      setSetupFee('0')
      setTrialDays('0')
      setDescription('')
      setVisibility('public')
      setActive(true)
      setFeatureLimits('{}')
      setAddons('[]')
      setOptionalFeatures('[]')
    }catch(err:any){
      setMsg(err.detail || err.message || 'Create failed')
    }
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>Create Plan</h2>
      <form onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
        <label><span>Name</span><input value={name} onChange={e=>setName(e.target.value)} required /></label>
        <label><span>Slug</span><input value={slug} onChange={e=>setSlug(e.target.value)} required /></label>
        <label><span>Price</span><input value={price} onChange={e=>setPrice(e.target.value)} type="number" step="0.01" /></label>
        <label><span>Setup Fee</span><input value={setupFee} onChange={e=>setSetupFee(e.target.value)} type="number" step="0.01" /></label>
        <label><span>Billing</span><select value={billing} onChange={e=>setBilling(e.target.value)}>{BILLING_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}</select></label>
        <label><span>Trial Days</span><input value={trialDays} onChange={e=>setTrialDays(e.target.value)} type="number" /></label>
        <label><span>Visibility</span><select value={visibility} onChange={e=>setVisibility(e.target.value)}>{VISIBILITY_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}</select></label>
        <label><span>Active</span><select value={active ? 'true' : 'false'} onChange={e=>setActive(e.target.value === 'true')}><option value='true'>Yes</option><option value='false'>No</option></select></label>
        <label><span>Description</span><textarea value={description} onChange={e=>setDescription(e.target.value)} rows={3} /></label>
        <label><span>Feature Limits (JSON)</span><textarea value={featureLimits} onChange={e=>setFeatureLimits(e.target.value)} rows={3} /></label>
        <label><span>Add-ons (JSON Array)</span><textarea value={addons} onChange={e=>setAddons(e.target.value)} rows={3} /></label>
        <label><span>Optional Features (JSON Array)</span><textarea value={optionalFeatures} onChange={e=>setOptionalFeatures(e.target.value)} rows={3} /></label>
        <button type="submit">Create</button>
      </form>
      <p>{msg}</p>
    </div>
  )
}
