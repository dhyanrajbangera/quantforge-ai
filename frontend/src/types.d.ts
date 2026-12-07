declare module 'plotly.js-basic-dist-min';

interface GoogleCredentialResponse { credential?: string }
interface GoogleIdentityOptions {
  client_id: string;
  nonce?: string;
  auto_select?: boolean;
  callback: (response: GoogleCredentialResponse) => void;
}
interface Window {
  google?: { accounts: { id: {
    initialize: (options: GoogleIdentityOptions) => void;
    renderButton: (parent: HTMLElement, options: Record<string, string | number>) => void;
  } } };
}

interface ImportMetaEnv { readonly VITE_GOOGLE_CLIENT_ID?: string; readonly VITE_DEMO_MODE?: string }
interface ImportMeta { readonly env: ImportMetaEnv }
