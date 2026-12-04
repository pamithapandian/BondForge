import { AlertCircle, LoaderCircle } from 'lucide-react'
export function Loading({ label = 'Calculating with BondForge…' }: { label?: string }) { return <div className="request-state loading-state"><LoaderCircle className="spin" size={20} /><span>{label}</span></div> }
export function ErrorBox({ message }: { message: string }) { return <div className="error-box" role="alert"><AlertCircle size={18} /><div><strong>Request could not be completed</strong><p>{message}</p></div></div> }
export function Empty({ title, detail }: { title: string; detail: string }) { return <div className="empty-state"><div className="empty-icon"><AlertCircle size={20} /></div><strong>{title}</strong><p>{detail}</p></div> }
