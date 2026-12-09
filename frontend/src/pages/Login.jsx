import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { movies } from '../data/movies'
import { authApi } from '../lib/ai'
import { useStore } from '../store'
import { Logo, Poster } from '../components/ui'

// Tài khoản demo cho buổi bảo vệ: bấm là vào (chưa có thì tự tạo)
const DEMO = { name: 'Minh Anh', email: 'demo@cinemind.vn', password: 'demo1234' }

// Đăng nhập thật: email + mật khẩu → backend (app/auth.py) trả token; My List + lịch sử chat lưu theo tài khoản
export default function Login() {
  const { login } = useStore()
  const navigate = useNavigate()
  const from = useLocation().state?.from || '/chat'
  const [mode, setMode] = useState('login') // login | register
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [pw, setPw] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const isReg = mode === 'register'

  const finish = async (session) => {
    const pending = await login(session)
    navigate(from, { replace: true })
    if (pending) setTimeout(pending, 0) // chạy tiếp thao tác đang dở (lưu phim, xem chi tiết…)
  }

  const run = async (fn) => {
    setErr('')
    setBusy(true)
    try {
      await finish(await fn())
    } catch (e) {
      setErr(e.message)
      setBusy(false)
    }
  }

  const submit = (e) => {
    e.preventDefault()
    if (isReg && !name.trim()) return setErr('Nhập tên hiển thị của bạn.')
    if (!/^\S+@\S+\.\S+$/.test(email)) return setErr('Email chưa đúng định dạng, ví dụ ban@email.com.')
    if (pw.length < 6) return setErr('Mật khẩu cần tối thiểu 6 ký tự.')
    run(() => (isReg ? authApi.register(name.trim(), email, pw) : authApi.login(email, pw)))
  }

  const demo = () => run(async () => {
    try {
      return await authApi.login(DEMO.email, DEMO.password)
    } catch (e) {
      if (e.status !== 401) throw e
      return authApi.register(DEMO.name, DEMO.email, DEMO.password) // lần đầu: tạo tài khoản demo
    }
  })

  const switchMode = () => { setMode(isReg ? 'login' : 'register'); setErr('') }

  return (
    <main className="view" id="v-login">
      <div className="login-art">
        <div className="mosaic" aria-hidden="true">{[...movies, ...movies.slice(0, 9)].map((m, i) => <Poster key={i} m={m} />)}</div>
      </div>
      <div className="login-form">
        <form onSubmit={submit} noValidate>
          <Logo />
          <h1>{isReg ? 'Tạo tài khoản' : 'Đăng nhập'}</h1>
          {isReg && (
            <label className="field" htmlFor="nm">Tên hiển thị
              <input id="nm" value={name} onChange={(e) => setName(e.target.value)} placeholder="Minh Anh" autoComplete="name" maxLength={60} />
            </label>
          )}
          <label className="field" htmlFor="em">Email
            <input id="em" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="ban@email.com" autoComplete="email" />
          </label>
          <label className="field" htmlFor="pw">Mật khẩu
            <input id="pw" type="password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder="Tối thiểu 6 ký tự"
              autoComplete={isReg ? 'new-password' : 'current-password'} maxLength={72} />
          </label>
          {err && <p className="err" role="alert">{err}</p>}
          <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? 'Đang xử lý…' : isReg ? 'Tạo tài khoản' : 'Đăng nhập'}</button>
          <button className="linkish" type="button" onClick={switchMode} style={{ justifySelf: 'center', background: 'none', border: 0, cursor: 'pointer' }}>
            {isReg ? 'Đã có tài khoản? Đăng nhập' : 'Chưa có tài khoản? Tạo tài khoản'}
          </button>
          <div className="or">hoặc</div>
          <button className="btn btn-ghost" type="button" onClick={demo} disabled={busy}>Dùng tài khoản demo</button>
          <Link className="linkish" to="/chat" style={{ justifySelf: 'center' }}>Tiếp tục chat không cần đăng nhập</Link>
        </form>
      </div>
    </main>
  )
}
