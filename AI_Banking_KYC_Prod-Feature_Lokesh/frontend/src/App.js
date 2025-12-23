import React, { useState, useEffect } from 'react';
import './App.css';
import './kyc-icons.css';

// helper to format bytes in a readable way
function formatBytes(bytes) {
  if (bytes === null || bytes === undefined) return '-';
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function RegisterForm({ onCancel, onRegistered }) {
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [gender, setGender] = useState('');
  const [dob, setDob] = useState('');
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [success, setSuccess] = useState('');
  const [isAdmin, setIsAdmin] = useState(false);

  const validate = () => {
    const e = {};
    if (!username || username.length < 3) e.username = 'Username must be at least 3 characters';
    if (!password || password.length < 6) e.password = 'Password must be at least 6 characters';
    if (password && new TextEncoder().encode(password).length > 72) e.password = 'Password too long (max 72 bytes)';
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) e.email = 'Invalid email';
    if (phone && !/^\+?\d{7,15}$/.test(phone)) e.phone = 'Invalid phone';
    if (dob && new Date(dob) > new Date()) e.dob = 'DOB cannot be in the future';
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError('');
    if (!validate()) return;
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, email, gender, dob, phone, is_admin: isAdmin }),
      });
      const ct = res.headers.get('content-type') || '';
      let body = ct.includes('application/json') ? await res.json() : await res.text();
      if (!res.ok) {
        setServerError(body.detail || body || 'Register failed');
        return;
      }
      setSuccess('User registered. You can now login.');
      setTimeout(() => {
        setSuccess('');
        onRegistered && onRegistered(username);
      }, 1500);
    } catch (err) {
      setServerError('Network error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <div className="brand">
        <div className="logo">K</div>
        <div>
          <h2 style={{margin:0}}>Create account</h2>
          <div className="small">Fill details to register</div>
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-row">
          <input className="input" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} />
          <div className="error">{errors.email}</div>
        </div>

        <div className="form-row">
          <input className="input" placeholder="Username" value={username} onChange={e => setUsername(e.target.value)} />
          <div className="error">{errors.username}</div>
        </div>

        <div className="form-row">
          <input className="input" type="password" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} />
          <div className="error">{errors.password}</div>
        </div>

        <div className="form-row">
          <select className="input select" value={gender} onChange={e => setGender(e.target.value)}>
            <option value="">Select gender (optional)</option>
            <option value="male">Male</option>
            <option value="female">Female</option>
            <option value="other">Other</option>
          </select>
        </div>

        <div className="form-row">
          <input className="input" type="date" value={dob} onChange={e => setDob(e.target.value)} />
          <div className="error">{errors.dob}</div>
        </div>

        <div className="form-row">
          <input className="input" placeholder="Phone (e.g. +123...)" value={phone} onChange={e => setPhone(e.target.value)} />
          <div className="error">{errors.phone}</div>
        </div>

        {serverError && <div className="error" role="alert" style={{marginBottom:'0.75rem'}}>{serverError}</div>}
        {success && <div className="toast toast-success">{success}</div>}

        <div style={{display:'flex', gap:'0.5rem', marginTop:'0.5rem'}}>
          <label style={{display:'flex', alignItems:'center', gap:'.5rem'}} className="small">
            <input type="checkbox" checked={isAdmin} onChange={e => setIsAdmin(e.target.checked)} /> Make admin (first user only)
          </label>
        </div>
        <div style={{display:'flex', gap:'0.5rem', marginTop:'0.5rem'}}>
          <button className="btn btn-primary" type="submit" disabled={loading}>{loading ? 'Registering...' : 'Register'}</button>
          <button className="btn btn-secondary" type="button" onClick={onCancel}>Cancel</button>
        </div>
      </form>
    </div>
  );
}

function LoginCard({ username, setUsername, password, setPassword, handleLogin, onShowRegister }) {
  return (
    <div className="card">
      <div className="brand">
        <div className="logo">TCS</div>
        <div>
          <h2 style={{margin:0}}>Sign in</h2>
          <div className="small">Welcome</div>
        </div>
      </div>

      <div className="form-row">
        <input className="input" placeholder="Username" value={username} onChange={e => setUsername(e.target.value)} />
      </div>
      <div className="form-row">
        <input className="input" placeholder="Password" type="password" value={password} onChange={e => setPassword(e.target.value)} />
      </div>
      <div style={{display:'flex', gap:'0.5rem', marginTop:'0.5rem'}}>
        <button className="btn btn-primary" onClick={handleLogin}>Login</button>
        <button className="btn btn-secondary" onClick={onShowRegister}>Register</button>
        {/* subtle note under login/register */}
        
      </div>
      <div style={{ marginTop: '0.6rem' }}>
        <div className="info-note">Please login to upload documents</div>
      </div>
    </div>
  );
}

function KYCCard({ handleUpload, handleSubmit, file, token }) {
  return (
    <div className="card">
      <div className="brand">
        <div className="logo">U</div>
        <div>
          <h2 style={{margin:0}}>KYC Upload</h2>
          <div className="small">Upload document for verification</div>
        </div>
      </div>

      <div className="form-row">
        <input type="file" className="input" onChange={handleUpload} />
      </div>
      <div style={{display:'flex', gap:'0.5rem', marginTop:'0.5rem'}}>
        <button className="btn btn-primary" onClick={handleSubmit}>Upload</button>
        {token && <div className="small" style={{alignSelf:'center'}}>Token acquired</div>}
      </div>
    </div>
  );
}

function UploadDocsCard({ token, onUploaded }) {
  const [idProof, setIdProof] = useState(null);
  const [addrProof, setAddrProof] = useState(null);
  const [photo, setPhoto] = useState(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  const handleSubmit = async () => {
    if (!idProof || !addrProof || !photo) {
      setMessage('Please attach ID proof, Address proof, and Photo');
      return;
    }
    setLoading(true);
    setMessage('');
    try {
      const fd = new FormData();
      fd.append('id_proof', idProof);
      fd.append('address_proof', addrProof);
      fd.append('photo', photo);

      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await fetch('http://localhost:8000/kyc/upload', {
        method: 'POST',
        headers,
        body: fd,
      });
      // backend returns json
      const data = await res.json();
      if (!res.ok) {
        // If backend returned structured OCR failures, show popup and prompt reupload
        const detail = data && data.detail ? data.detail : null;
        if (detail && Array.isArray(detail.failures) && detail.failures.length > 0) {
          let msg = 'Failed for the following documents:\n';
          detail.failures.forEach(f => {
            msg += `- ${f.field} (${f.filename}): ${f.reason}\n`;
            // clear the specific file so the user can re-select it easily
            if (f.field === 'id_proof') setIdProof(null);
            if (f.field === 'address_proof') setAddrProof(null);
            if (f.field === 'photo') setPhoto(null);
          });
          alert(msg);
          setMessage(msg);
        } else {
          setMessage(data.detail || JSON.stringify(data));
        }
      } else {
        setMessage('Documents uploaded successfully');
        // clear selections
        setIdProof(null); setAddrProof(null); setPhoto(null);
        if (onUploaded) onUploaded();
      }
    } catch (err) {
      setMessage('Network error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <div className="brand">
        <div className="logo">U</div>
        <div>
          <h2 style={{ margin: 0 }}>Upload documents</h2>
          {/* <div className="small">Upload ID proof, Address proof and a Photo</div> */}
          <div className="small" style={{ marginTop: 6 }}>Valid Documents for ID proof/Address proof: Aadhaar Card, Passport, Driving License, Voter ID, PAN Card</div>
        </div>
      </div>

      <div className="form-row">
        <label className="small">ID Proof</label>
        <input className="input" type="file" accept="image/*,application/pdf" onChange={e => setIdProof(e.target.files[0])} />
        {idProof && <div className="small">Selected: {idProof.name}</div>}
      </div>

      <div className="form-row">
        <label className="small">Address Proof</label>
        <input className="input" type="file" accept="image/*,application/pdf" onChange={e => setAddrProof(e.target.files[0])} />
        {addrProof && <div className="small">Selected: {addrProof.name}</div>}
      </div>

      <div className="form-row">
        <label className="small">Photo</label>
        <input className="input" type="file" accept="image/*" onChange={e => setPhoto(e.target.files[0])} />
        {photo && <div className="small">Selected: {photo.name}</div>}
      </div>

      {message && <div className="error" style={{ marginTop: 8 }}>{message}</div>}

      <div style={{ display: 'flex', gap: '.5rem', marginTop: '0.5rem' }}>
        <button className="btn btn-primary" onClick={handleSubmit} disabled={loading}>
          {loading ? 'Uploading...' : 'Upload documents'}
        </button>
      </div>
    </div>
  );
}

// MyUploadsCard: lists authenticated user's own uploads
function MyUploadsCard({ token, refreshTick }) {
  const [kycs, setKycs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [modalData, setModalData] = useState(null);
  const [modalAudit, setModalAudit] = useState([]);
  const [modalAuditLoading, setModalAuditLoading] = useState(false);

  const headers = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => {
    let cancelled = false;
    const doFetch = async () => {
      if (!token) return;
      setLoading(true);
      try {
        const res = await fetch('http://localhost:8000/kyc/me', { headers });
        if (!res.ok) { setMsg('Failed to fetch uploads'); setKycs([]); return; }
        const data = await res.json();
        if (!cancelled) setKycs(data);
      } catch (err) {
        if (!cancelled) setMsg('Network error');
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    doFetch();
    return () => { cancelled = true; };
  }, [token, refreshTick]);

  const fetchMy = async () => {
    if (!token) return;
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/kyc/me', { headers });
      if (!res.ok) { setMsg('Failed to fetch uploads'); setKycs([]); setLoading(false); return; }
      const data = await res.json();
      setKycs(data);
    } catch (err) {
      setMsg('Network error');
    } finally {
      setLoading(false);
    }
  };

  const viewDoc = async (k) => {
    setModalData(k);
    setModalOpen(true);
    setModalAuditLoading(true);
    try {
      const res = await fetch(`http://localhost:8000/kyc/${k.id}/audit`, { headers });
      if (!res.ok) { setModalAudit([]); setModalAuditLoading(false); return; }
      const data = await res.json();
      setModalAudit(data);
    } catch (err) {
      setModalAudit([]);
    } finally {
      setModalAuditLoading(false);
    }
  };

  return (
    <div className="card">
      <h3 style={{margin:0}}>My Uploads</h3>
      <div className="small">View documents you uploaded</div>
      <div style={{marginTop: '0.75rem'}}>
        {msg && <div className="error">{msg}</div>}
        <div style={{display:'flex', gap:'0.5rem', marginTop:'0.5rem'}}>
          <button className="btn btn-secondary" onClick={fetchMy} disabled={loading}>{loading ? 'Loading...' : 'Refresh'}</button>
        </div>

        <div style={{marginTop:'0.75rem'}}>
          {kycs.length === 0 && <div className="small">No records</div>}
          {kycs.map(k => (
            <div key={k.id} style={{padding:'0.5rem', border:'1px solid #eee', marginBottom:'.5rem'}}>
              <div style={{display:'flex', justifyContent:'space-between', alignItems:'baseline'}}>
                <div>
                  <strong>{k.filename}</strong>
                  <div className="small">{k.doc_type || 'Unknown'} • {k.file_size ? formatBytes(k.file_size) : '-'}</div>
                  <div className="small">{new Date(k.created_at).toLocaleString()}</div>
                </div>
                <div style={{display:'flex', gap:'.5rem'}}>
                  {/* Remove View button for normal users, only show green check if kyc_passed is true */}
                  {k.extracted && k.extracted.kyc_passed === true && (
                    <span className="kyc-check" title="KYC Passed">✔️</span>
                  )}
                </div>
              </div>
              <div style={{marginTop:6}}>
                <div className="small">Status: {k.status}</div>
              </div>
            </div>
          ))}
        </div>

        {modalOpen && modalData && (
          <div className="modal-overlay" onClick={() => setModalOpen(false)}>
            <div className="modal-content" onClick={e => e.stopPropagation()}>
              <button className="modal-close" onClick={() => setModalOpen(false)}>×</button>
              <h3 style={{marginTop:0}}>{modalData.filename}</h3>
              <div className="small">Uploaded: {new Date(modalData.created_at).toLocaleString()}</div>
              <div className="small">Type: {modalData.doc_type || 'Unknown'} • Size: {modalData.file_size ? formatBytes(modalData.file_size) : '-'}</div>
              <div className="small">Uploaded by: {modalAudit.find(a => a.action && a.action.toLowerCase().includes('upload'))?.actor_username || 'Unknown'}</div>
              <div style={{marginTop:10}}>
                <pre style={{whiteSpace:'pre-wrap', maxHeight:'40vh', overflow:'auto'}}>{JSON.stringify(modalData.extracted || {}, null, 2)}</pre>
              </div>
              <div style={{marginTop:10}}>
                <h4 style={{margin:'0 0 .5rem 0'}}>Activity</h4>
                {modalAuditLoading ? <div className="small">Loading...</div> : (
                  modalAudit.length === 0 ? <div className="small">No audit entries</div> : (
                    <ul style={{maxHeight:'20vh', overflow:'auto', paddingLeft:'1rem'}}>
                      {modalAudit.map(a => (
                        <li key={a.id} className="small">{a.action} — {new Date(a.timestamp).toLocaleString()}</li>
                      ))}
                    </ul>
                  )
                )}
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}

function ProfileCard({ user }) {
  if (!user) return null;
  return (
    <div className="card">
      <h3 style={{margin:0}}>Profile</h3>
      <div className="small">Your account details</div>
      <div style={{marginTop:8}}>
        <div><strong>{user.username}</strong></div>
        <div className="small">{user.email || ''}</div>
        <div className="small">Phone: {user.phone || '-'}</div>
        <div className="small">Gender: {user.gender || '-'}</div>
        <div className="small">DOB: {user.dob || '-'}</div>
      </div>
    </div>
  );
}

function AdminDashboard({ token }) {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(false);
  const headers = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => {
    setLoading(true);
    fetch('http://localhost:8000/admin/metrics', { headers })
      .then(res => res.json())
      .then(setMetrics)
      .catch(() => setMetrics(null))
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) return <div className="card"><h3>Dashboard</h3><div>Loading...</div></div>;
  if (!metrics) return <div className="card"><h3>Dashboard</h3><div>No metrics available</div></div>;

  return (
    <div className="card">
      <h3 style={{margin:0}}>Dashboard</h3>
      <div className="small">Document Upload Metrics & Approvals</div>
      <div style={{marginTop:'1rem',display:'flex',gap:'2rem'}}>
        <div>
          <div><strong>Total Uploads:</strong> {metrics.total_uploads}</div>
          <div><strong>Pending:</strong> {metrics.pending}</div>
          <div><strong>Approved:</strong> {metrics.approved}</div>
          <div><strong>Rejected:</strong> {metrics.rejected}</div>
          <div><strong>Failed:</strong> {metrics.failed}</div>
        </div>
        <div>
          <div><strong>Last Upload:</strong> {metrics.last_upload ? new Date(metrics.last_upload).toLocaleString() : '-'}</div>
          <div><strong>Last Approval:</strong> {metrics.last_approval ? new Date(metrics.last_approval).toLocaleString() : '-'}</div>
        </div>
      </div>
    </div>
  );
}

function AdminPanel({ token }) {
  const [users, setUsers] = useState([]);


  const [selectedUser, setSelectedUser] = useState(null);
  const [kycs, setKycs] = useState([]);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [modalData, setModalData] = useState(null);
  const [modalAudit, setModalAudit] = useState([]);
  const [modalAuditLoading, setModalAuditLoading] = useState(false);
  const [userAudits, setUserAudits] = useState([]);
  const [userAuditsLoading, setUserAuditsLoading] = useState(false);

  const headers = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => {
    fetchUsers();
  }, []);

  const viewDoc = async (k) => {
    setModalData(k);
    setModalOpen(true);
    setModalAuditLoading(true);
    try {
      const res = await fetch(`http://localhost:8000/kyc/${k.id}/audit`, { headers });
      if (!res.ok) { setModalAudit([]); setModalAuditLoading(false); return; }
      const data = await res.json();
      setModalAudit(data);
    } catch (err) {
      setModalAudit([]);
    } finally {
      setModalAuditLoading(false);
    }
  };

  // user uploads viewer for the current user (reuseable method)
  const fetchUserKyc = async (userId) => {
    if (!userId) return;
    try {
      const res = await fetch(`http://localhost:8000/admin/users/${userId}/kyc`, { headers });
      if (!res.ok) { setMsg('Failed to fetch user KYC'); return []; }
      const data = await res.json();
      return data;
    } catch (err) {
      setMsg('Network error');
      return [];
    }
  };

  const fetchUsers = async () => {
    try {
      const res = await fetch('http://localhost:8000/admin/users', { headers });
      if (!res.ok) { setMsg('Failed to fetch users'); return; }
      const data = await res.json();
      setUsers(data);
    } catch (err) {
      setMsg('Network error');
    }
  };

  const selectUser = async (u) => {
    setSelectedUser(u);
    try {
      const res = await fetch(`http://localhost:8000/admin/users/${u.id}/kyc`, { headers });
      const data = await res.json();
      setKycs(data);
    } catch (err) {
      setMsg('Network error');
    }

    // fetch user audit entries
    setUserAuditsLoading(true);
    try {
      const r2 = await fetch(`http://localhost:8000/admin/users/${u.id}/audit`, { headers });
      if (!r2.ok) { setUserAudits([]); setUserAuditsLoading(false); return; }
      const d2 = await r2.json();
      setUserAudits(d2);
    } catch (err) {
      setUserAudits([]);
    } finally {
      setUserAuditsLoading(false);
    }
  };

  const uploadForUser = async () => {
    if (!selectedUser || !file) { setMsg('Select user and file'); return; }
    setLoading(true);
    const fd = new FormData();
    fd.append('file', file);
    try {
      const res = await fetch(`http://localhost:8000/admin/users/${selectedUser.id}/kyc/upload`, { method: 'POST', headers, body: fd });
      const data = await res.json();
      if (!res.ok) {
        const detail = data && data.detail ? data.detail : null;
        if (detail && Array.isArray(detail.failures) && detail.failures.length > 0) {
          let msg = 'Failed for the following documents:\n';
          detail.failures.forEach(f => {
            msg += `- ${f.field} (${f.filename})\n`;//: ${f.reason}
            if (f.field === 'file') setFile(null);
          });
          alert(msg);
          setMsg(msg);
        } else {
          setMsg(data.detail || 'Upload failed');
        }
      } else { setMsg('Uploaded'); selectUser(selectedUser); }
    } catch (err) { setMsg('Network error'); }
    setLoading(false);
  };

  const updateStatus = async (kycId, status) => {
    try {
      const res = await fetch(`http://localhost:8000/admin/kyc/${kycId}`, { method: 'PATCH', headers: { ...headers, 'Content-Type':'application/json' }, body: JSON.stringify({ status }) });
      const data = await res.json();
      if (!res.ok) setMsg(data.detail || 'Update failed'); else { setMsg('Status updated'); selectUser(selectedUser); }
    } catch (err) { setMsg('Network error'); }
  };

  return (
    <div>
      <div className="card">
        <AdminDashboard token={token} />
      </div>
      <div className="card">
        <h3 style={{margin:0}}>Admin: Users</h3>
        <div className="small">Manage users and their KYC</div>
        <div style={{marginTop: '0.75rem'}}>
          {msg && <div className="error">{msg}</div>}
          <div style={{display:'flex', gap:'1rem', marginTop:'0.5rem'}}>
            <div style={{minWidth:340}}>
              <h4 style={{margin:'0 0 0.5rem 0'}}>Users</h4>
              {users.map(u => (
                <div key={u.id} style={{padding: '0.35rem 0', borderBottom:'1px solid #eee', cursor:'pointer'}} onClick={() => selectUser(u)}>
                  <strong>{u.username}</strong><div className="small">{u.email || ''} {u.is_admin ? ' (admin)' : ''}</div>
                </div>
              ))}
            </div>
            <div style={{flex:1}}>
              {selectedUser ? (
                <div>
                  <h4 style={{margin:'0 0 0.5rem 0'}}>Selected: {selectedUser.username}</h4>
                  <div className="small">Email: {selectedUser.email}</div>
                  <div className="small">Phone: {selectedUser.phone}</div>

                  <div style={{marginTop:'0.5rem'}}>
                    <label className="small">Upload file for user</label>
                    <div className="small" style={{marginTop:6}}>Accepted ID/address proof documents: Aadhaar Card, Passport, Driving License, Voter ID, PAN Card</div>
                    <input type="file" className="input" onChange={e => setFile(e.target.files[0])} />
                    <div style={{display:'flex', gap:'.5rem', marginTop:'.5rem'}}>
                      <button className="btn btn-primary" onClick={uploadForUser} disabled={loading}>{loading ? 'Uploading...' : 'Upload'}</button>
                    </div>
                  </div>

                  <div style={{marginTop:'0.75rem'}}>
                    <h4 style={{margin:'0 0 0.5rem 0'}}>KYC Records</h4>
                    {kycs.length === 0 && <div className="small">No records</div>}
                    {kycs.map(k => (
                      <div key={k.id} style={{padding:'0.5rem', border:'1px solid #eee', marginBottom:'.5rem'}}>
                        <div style={{display:'flex', justifyContent:'space-between', alignItems:'baseline'}}>
                          <div><strong>{k.filename}</strong> <span className="small">{new Date(k.created_at).toLocaleString()}</span></div>
                          <div style={{display:'flex', gap:'.5rem'}}>
                            {/* Green/Red check for KYC status */}
                            {k.extracted && (k.extracted.kyc_passed === true ? (
                              <span className="kyc-check" title="KYC Passed" style={{color:'#22c55e'}}>✔️</span>
                            ) : k.extracted && k.extracted.kyc_passed === false ? (
                              <span className="kyc-check" title="KYC Failed" style={{color:'#ef4444'}}>❌</span>
                            ) : null)}
                            <button className="btn btn-secondary" onClick={() => viewDoc(k)}>View</button>
                          </div>
                        </div>
                        <div style={{marginTop:6}}>
                          <select onChange={e => updateStatus(k.id, e.target.value)} value={k.status} className="input select">
                            <option>Pending</option>
                            <option>Success</option>
                            <option>Failed</option>
                            <option>Approved</option>
                            <option>Rejected</option>
                          </select>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div style={{marginTop:'0.75rem'}}>
                    <h4 style={{margin:'0 0 0.5rem 0'}}>User Activity</h4>
                    {userAuditsLoading ? <div className="small">Loading...</div> : (
                      userAudits.length === 0 ? <div className="small">No recent activity</div> : (
                        <ul style={{paddingLeft:'1rem'}}>
                          {userAudits.map(a => (
                            <li key={a.id} className="small">{a.action} {a.kyc ? `(KYC: ${a.kyc.filename})` : (a.kyc_id ? `(KYC ${a.kyc_id})` : '')} {a.actor_username ? `by ${a.actor_username}` : ''} — {new Date(a.timestamp).toLocaleString()}</li>
                          ))}
                        </ul>
                      )
                    )}
                  </div>
                </div>
              ) : (
                <div className="small">Select a user to view details</div>
              )}
            </div>
          </div>

          {/* Modal for viewing document details */}
          {modalOpen && modalData && (
            <div className="modal-overlay" onClick={() => setModalOpen(false)}>
              <div className="modal-content" onClick={e => e.stopPropagation()}>
                <button className="modal-close" onClick={() => setModalOpen(false)}>×</button>
                <h3 style={{marginTop:0}}>{modalData.filename}
                  {modalData.extracted && (modalData.extracted.kyc_passed === true ? (
                    <span className="kyc-check" title="KYC Passed" style={{color:'#22c55e',marginLeft:8}}>✔️</span>
                  ) : modalData.extracted && modalData.extracted.kyc_passed === false ? (
                    <span className="kyc-check" title="KYC Failed" style={{color:'#ef4444',marginLeft:8}}>❌</span>
                  ) : null)}
                </h3>
                <div className="doc-details">
                  <div style={{display:'flex', gap:'2rem', marginBottom:'1rem'}}>
                    <div>
                      <div><strong>Type:</strong> {modalData.doc_type || 'Unknown'}</div>
                      <div><strong>Size:</strong> {modalData.file_size ? formatBytes(modalData.file_size) : '-'}</div>
                      <div><strong>Status:</strong> {modalData.status}</div>
                      <div><strong>Uploaded:</strong> {new Date(modalData.created_at).toLocaleString()}</div>
                    </div>
                    {modalData.extracted && modalData.extracted.extracted && (
                      <div>
                        <div><strong>Name:</strong> {modalData.extracted.extracted.full_name || '-'}</div>
                        <div><strong>DOB:</strong> {modalData.extracted.extracted.date_of_birth || '-'}</div>
                        <div><strong>ID Number:</strong> {modalData.extracted.extracted.id_number || '-'}</div>
                        <div><strong>Address:</strong> {modalData.extracted.extracted.address || '-'}</div>
                      </div>
                    )}
                  </div>
                  {/* Show remarks as error if kyc_passed is false */}
                  {modalData.extracted && modalData.extracted.kyc_passed === false && modalData.extracted.reasons && (
                    <div className="error" style={{marginBottom:'1rem'}}>
                      <strong>Remarks:</strong>
                      <ul style={{margin:'0.5em 0 0 1.5em'}}>
                        {modalData.extracted.reasons.map((r, i) => <li key={i}>{r}</li>)}
                      </ul>
                    </div>
                  )}
                  <div style={{marginTop:'1rem'}}>
                    <h4 style={{margin:'0 0 .5rem 0'}}>Raw Extraction</h4>
                    <pre style={{whiteSpace:'pre-wrap', maxHeight:'30vh', overflow:'auto', background:'#f8fafc', borderRadius:'8px', padding:'1em', fontSize:'0.95em'}}>{JSON.stringify(modalData.extracted || {}, null, 2)}</pre>
                  </div>
                  <div style={{marginTop:10}}>
                    <h4 style={{margin:'0 0 .5rem 0'}}>Activity</h4>
                    {modalAuditLoading ? <div className="small">Loading...</div> : (
                      modalAudit.length === 0 ? <div className="small">No audit entries</div> : (
                        <ul style={{maxHeight:'20vh', overflow:'auto', paddingLeft:'1rem'}}>
                          {modalAudit.map(a => (
                            <li key={a.id} className="small">{a.action} {a.actor_username ? `by ${a.actor_username}` : ''} — {new Date(a.timestamp).toLocaleString()}</li>
                          ))}
                        </ul>
                      )
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}

/* Header component */
function Header({ currentUser, token, onLogout, onLoginClick, onRegisterClick }) {
  return (
    <header className="app-header">
      <div className="header-left">
        <div className="header-brand" style={{display:'flex', alignItems:'center', gap:'.75rem'}}>
          <div className="logo" style={{width:40,height:40,borderRadius:8,background:'linear-gradient(135deg,var(--primary),var(--accent))',display:'flex',alignItems:'center',justifyContent:'center',color:'#fff',fontWeight:700}}>TCS</div>
          <div style={{fontWeight:700,fontSize:'1rem'}}>Banking KYC Document Upload & Verification</div>
        </div>
      </div>
      <div className="header-right">
        {token ? (
          <div className="header-user" style={{display:'flex',alignItems:'center',gap:'.5rem'}}>
            <span className="header-username small">Signed in: <strong>{currentUser?.username || 'User'}</strong></span>
            <button className="btn btn-secondary" onClick={onLogout} style={{marginLeft:'0.75rem'}}>Logout</button>
          </div>
        ) : (
          <div style={{display:'flex', gap:'.5rem'}}>
            {/* <button className="btn btn-secondary" onClick={onLoginClick}>Log in</button> */}
            <button className="btn btn-primary" onClick={onRegisterClick}>Register</button>
          </div>
        )}
      </div>
    </header>
  );
}

function App() {
  const [file, setFile] = useState(null);
  const [token, setToken] = useState('');
  const [isAdmin, setIsAdmin] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showRegister, setShowRegister] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });
  const [uploadsRefreshTick, setUploadsRefreshTick] = useState(0);

  const handleUpload = (e) => setFile(e.target.files[0]);

  const handleLogin = async () => {
    try {
      const res = await fetch('http://localhost:8000/auth/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      if (!res.ok) {
        setMessage({ text: 'Login failed', type: 'error' });
        setTimeout(() => setMessage({ text: '', type: '' }), 3000);
        return;
      }
      const data = await res.json();
      setToken(data.access_token);
      setIsAdmin(!!data.is_admin);
      setMessage({ text: 'Logged in', type: 'success' });
      setTimeout(() => setMessage({ text: '', type: '' }), 3000);
    } catch (err) {
      console.error('Login error', err);
      alert('Network error: ' + err.message);
    }
  };

  const handleRegister = () => setShowRegister(true);

  const handleLogout = () => {
    setToken('');
    setIsAdmin(false);
    setCurrentUser(null);
    setUsername('');
    setPassword('');
    setMessage({text:'Logged out', type:'success'});
    setTimeout(() => setMessage({text:'', type:''}), 2000);
  };

  const handleSubmit = async () => {
    if (!file) { alert('Please choose a file'); return; }
    const formData = new FormData();
    formData.append('file', file);
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    try {
      const response = await fetch('http://localhost:8000/kyc/upload', {
        method: 'POST', headers, body: formData,
      });
      const data = await response.json();
      alert(JSON.stringify(data));
    } catch (err) {
      console.error('Upload error', err);
      alert('Network error: ' + err.message);
    }
  };

  useEffect(() => {
    let cancelled = false;
    if (!token) { setCurrentUser(null); return; }
    const fetchProfile = async () => {
      try {
        const res = await fetch('http://localhost:8000/auth/me', { headers: { Authorization: `Bearer ${token}` } });
        if (!res.ok) { setMessage({ text: 'Failed to fetch profile', type: 'error' }); return; }
        const data = await res.json();
        if (!cancelled) setCurrentUser(data);
      } catch (err) {
        if (!cancelled) setMessage({ text: 'Network error', type: 'error' });
      }
    };
    fetchProfile();
    return () => { cancelled = true; };
  }, [token]);

  return (
    <>
      <Header currentUser={currentUser} token={token} onLogout={handleLogout} onLoginClick={() => window.scrollTo({top:0, behavior:"smooth"})} onRegisterClick={() => setShowRegister(true)} />
      <div className="app-wrap">
      {message.text && (
        <div className={`toast ${message.type === 'success' ? 'toast-success' : 'toast-error'}`}>
          {message.text}
        </div>
      )}
      <div className={`auth-grid ${isAdmin ? 'admin-mode' : ''}`}>
        {!token ? (
          // show login + register (left column)
          <>
            <LoginCard
              username={username}
              setUsername={setUsername}
              password={password}
              setPassword={setPassword}
              handleLogin={handleLogin}
              onShowRegister={handleRegister}
            />

            
          </>
        ) : (
          // when logged in, show upload card(s) or admin view
          <>
            <div className="logcard">
              <h3 style={{margin:0}}>Logged in as {currentUser?.username || username || 'user'}{isAdmin ? ' (admin)' : ''}</h3>
              <div className="small">You can now upload required documents</div>
              <ProfileCard user={currentUser} />
              <div style={{marginTop:8, display:'flex', gap:'.5rem'}}>
                <button className="btn btn-secondary" onClick={handleLogout}>Logout</button>
              </div>
            </div>
            
            {isAdmin ? <AdminPanel token={token} /> : (
              <div style={{display:'flex', flexDirection:'column', gap:'1rem'}}>
                <UploadDocsCard token={token} onUploaded={() => setUploadsRefreshTick(t => t + 1)} />
                <MyUploadsCard token={token} refreshTick={uploadsRefreshTick} />
              </div>
            )}
          </>
        )}

        {showRegister && (
          <RegisterForm
            onCancel={() => setShowRegister(false)}
            onRegistered={(u) => { setShowRegister(false); if (u) setUsername(u); }}
          />
        )}
      </div>
    </div>
    </>
  );
}

export default App;