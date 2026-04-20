import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ClerkProvider } from '@clerk/clerk-react'
import './index.css'
import App from './App.jsx'

const PUBLISHABLE_KEY = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY

// Conditional rendering to allow "Demo Mode" without Clerk keys
const Root = () => {
  if (!PUBLISHABLE_KEY || PUBLISHABLE_KEY === "pk_test_placeholder") {
    console.warn("Predictor Pro V2: Running in DEMO MODE (No Clerk Key found)");
    return <App isDemo={true} />;
  }

  return (
    <ClerkProvider publishableKey={PUBLISHABLE_KEY}>
      <App isDemo={false} />
    </ClerkProvider>
  );
};

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <Root />
  </StrictMode>,
)
