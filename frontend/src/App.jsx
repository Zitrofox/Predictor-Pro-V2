import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import * as Clerk from '@clerk/clerk-react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell 
} from 'recharts';
import { 
  Search, ShieldCheck, Zap, TrendingUp, AlertCircle, Info, Activity, Lock, ExternalLink
} from 'lucide-react';
import './App.css';

// --- Sub-components (Recharts & Skeletons) ---

const PredictionChart = ({ data }) => {
  const chartData = [
    { name: 'HT Over 0.5', value: data.probabilities.ht_over_05, color: '#00f2ff' },
    { name: 'FT Over 2.5', value: data.probabilities.ft_over_25, color: '#ff0080' }
  ];

  return (
    <div className="chart-wrapper">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart layout="vertical" data={chartData} margin={{ left: -20, right: 20 }}>
          <XAxis type="number" hide domain={[0, 100]} />
          <YAxis 
            dataKey="name" 
            type="category" 
            axisLine={false} 
            tickLine={false}
            tick={{ fill: '#8b949e', fontSize: 10, fontWeight: 800 }}
          />
          <Tooltip 
            cursor={{ fill: 'rgba(255,255,255,0.05)' }} 
            contentStyle={{ background: '#12161f', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
          />
          <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={20}>
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

const SkeletonCard = () => (
  <div className="prediction-card glass skeleton-loading">
    <div className="skeleton" style={{ height: '30px', width: '60%', marginBottom: '1rem' }} />
    <div className="card-content">
      <div className="skeleton" style={{ height: '150px' }} />
    </div>
  </div>
);

// --- Main App Component ---

function App({ isDemo = false }) {
  // Safe Hook Access
  const clerkUser = isDemo ? { firstName: 'Demo', emailAddresses: [{ emailAddress: 'demo@predictorpro.ai' }] } : Clerk.useUser()?.user;
  const clerkAuth = isDemo ? { getToken: () => Promise.resolve('demo_token') } : Clerk.useAuth();
  
  const [matchInputs, setMatchInputs] = useState([
    { home: '', away: '' },
    { home: '', away: '' },
    { home: '', away: '' }
  ]);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [isPro, setIsPro] = useState(isDemo); // Default to PRO in demo to show features
  const [errorStatus, setErrorStatus] = useState(null);

  const isSignedIn = isDemo ? true : !!clerkUser;

  // Sync user status with DB
  useEffect(() => {
    if (isSignedIn && !isDemo) {
      const syncUser = async () => {
        try {
          const token = await clerkAuth.getToken();
          const response = await fetch('http://localhost:8000/api/user/me', {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          const data = await response.json();
          setIsPro(data.is_pro);
        } catch (e) {
          console.error("Sync error", e);
        }
      };
      syncUser();
    }
  }, [isSignedIn, isDemo]);

  const handleInputChange = (index, field, value) => {
    const newInputs = [...matchInputs];
    newInputs[index][field] = value;
    setMatchInputs(newInputs);
  };

  const handleAnalyze = async () => {
    setLoading(true);
    setResults(null);
    setErrorStatus(null);
    try {
      const token = isDemo ? 'demo_token' : await clerkAuth.getToken();
      const response = await fetch('http://localhost:8000/api/predict-live', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(matchInputs.filter(m => m.home && m.away))
      });
      
      const data = await response.json();
      if (response.ok) {
        setResults(data.results);
      } else {
        setErrorStatus(data.detail);
      }
    } catch (error) {
      console.error("Error analyzing matches:", error);
      setErrorStatus("Connection Error: ¿Está el backend encendido?");
    } finally {
      setTimeout(() => setLoading(false), 600);
    }
  };

  const handleUpgrade = async () => {
    if (isDemo) {
      alert("En modo DEMO, el flujo de Stripe está simulado.");
      setIsPro(true);
      return;
    }
    try {
      const token = await clerkAuth.getToken();
      const response = await fetch('http://localhost:8000/api/payments/checkout', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.url) {
        window.location.href = data.url;
      }
    } catch (e) {
      console.error("Payment error", e);
    }
  };

  return (
    <div className="dashboard-container">
      {/* Header Section */}
      <header className="premium-header glass fade-in">
        <div className="brand">
          <img src="/logo.png" alt="Logo" className="logo-img" />
          <motion.h1 initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }}>
            PREDICTOR <span>PRO</span> V2
          </motion.h1>
        </div>
        
        <div className="header-actions">
          {isSignedIn ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              {isDemo && <div className="badge demo">DEMO MODE</div>}
              <div className={`badge ${isPro ? 'pro' : 'free'}`}>
                {isPro ? 'PRO ACCOUNT' : 'FREE PLAN'}
              </div>
              {!isDemo ? <Clerk.UserButton afterSignOutUrl="/" /> : <div className="user-icon-mock">👤</div>}
            </div>
          ) : (
            <div style={{ display: 'flex', gap: '1rem' }}>
              <Clerk.SignInButton mode="modal">
                <button className="auth-btn">Iniciar Sesión</button>
              </Clerk.SignInButton>
            </div>
          )}
        </div>
      </header>

      <main className="main-grid">
        {isSignedIn ? (
          <>
            {/* Left Panel: Inputs */}
            <section className="panel glass fade-in">
              <div className="panel-title">
                <Zap size={18} />
                Configuración de Análisis
              </div>
              
              <div className="match-inputs">
                {matchInputs.map((match, i) => (
                  <div key={i} className={`input-group ${(!isPro && i > 0) ? 'locked' : ''}`}>
                    <span className="match-idx">{i + 1}</span>
                    <input 
                      placeholder="Equipo Local" 
                      value={match.home}
                      disabled={!isPro && i > 0}
                      onChange={(e) => handleInputChange(i, 'home', e.target.value)}
                    />
                    <div className="vs-icon">VS</div>
                    <input 
                      placeholder="Visitante" 
                      value={match.away}
                      disabled={!isPro && i > 0}
                      onChange={(e) => handleInputChange(i, 'away', e.target.value)}
                    />
                    {!isPro && i > 0 && <Lock size={14} className="lock-icon" />}
                  </div>
                ))}
              </div>

              <button className="analyze-btn" onClick={handleAnalyze} disabled={loading}>
                {loading ? <Activity className="spin" size={20} /> : <Zap size={20} />}
                {loading ? 'ANALIZANDO...' : 'Iniciar Análisis IA'}
              </button>

              {!isPro && (
                <motion.div 
                  className="upgrade-teaser glass"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  style={{ marginTop: '2rem', padding: '1rem', borderRadius: '12px', border: '1px solid var(--accent-glow)' }}
                >
                  <div style={{ fontSize: '0.8rem', fontWeight: 800, marginBottom: '0.5rem' }}>🔥 DESBLOQUEA EL MODO PRO</div>
                  <p style={{ fontSize: '0.7rem', color: 'var(--text-dim)', marginBottom: '1rem' }}>
                    Analiza hasta 3 partidos simultáneamente y accede a modelos de mayor confianza.
                  </p>
                  <button className="upgrade-btn" onClick={handleUpgrade} style={{ width: '100%', padding: '0.5rem', background: 'var(--accent)', color: 'black', border: 'none', borderRadius: '8px', fontWeight: 900, fontSize: '0.7rem', cursor: 'pointer' }}>
                    MEJORAR AHORA
                  </button>
                </motion.div>
              )}
            </section>

            {/* Right Panel: Results */}
            <section className="results-panel">
              <div className="results-header">
                <h2>Laboratorio de Inferencia</h2>
                {errorStatus && (
                  <div className="error-banner">
                    <AlertCircle size={16} />
                    {errorStatus}
                  </div>
                )}
              </div>

              <div className="results-content">
                <AnimatePresence mode="wait">
                  {loading && <SkeletonCard />}
                  {results && results.map((res, i) => (
                    <motion.div key={i} className="prediction-card glass" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
                      <div className="card-top">
                        <div className="match-name">{res.match}</div>
                        <div className="model-badge">RF CONFIDENCE</div>
                      </div>
                      <div className="card-content">
                        <PredictionChart data={res} />
                        <div className="stats-grid">
                          <div className="stat-item">
                            <span className="stat-label">Power HT</span>
                            <span className="stat-value">{res.stats_summary.home_avg_ht} / {res.stats_summary.away_avg_ht}</span>
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  ))}
                  {!loading && !results && (
                    <div className="panel glass empty-state" style={{ textAlign: 'center', padding: '4rem' }}>
                      <Search size={48} style={{ opacity: 0.2, marginBottom: '1rem' }} />
                      <p>Esperando parámetros... </p>
                    </div>
                  )}
                </AnimatePresence>
              </div>
            </section>
          </>
        ) : (
          <section className="welcome-panel glass fade-in" style={{ gridColumn: 'span 2', padding: '6rem', textAlign: 'center' }}>
            <motion.div animate={{ scale: [1, 1.05, 1] }} transition={{ duration: 4, repeat: Infinity }}>
              <TrendingUp size={64} style={{ color: 'var(--accent)', marginBottom: '2rem' }} />
            </motion.div>
            <h1 style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>Bienvenido al Futuro de las Predicciones</h1>
            <p style={{ color: 'var(--text-dim)', fontSize: '1.2rem', maxWidth: '600px', margin: '0 auto 3rem' }}>
              Utiliza modelos de Random Forest entrenados con las mejores ligas del mundo para maximizar tu acierto en goles HT y FT.
            </p>
            <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
              <Clerk.SignUpButton mode="modal">
                <button className="auth-btn pro">Empezar Gratis</button>
              </Clerk.SignUpButton>
              <button className="auth-btn" onClick={() => window.open('https://t.me/zitrofox')}>Unirse a Telegram</button>
            </div>
          </section>
        )}
      </main>

      <footer className="v2-footer">
        Powered by API-Football • Random Forest • Clerk Auth • Stripe Payments
      </footer>
    </div>
  );
}

export default App;
