import { useEffect } from 'react';
import { useRegisterSW } from 'virtual:pwa-register/react';
import { toast } from 'sonner';

// Verifica de hora em hora se há versão nova (o navegador só checa sozinho ao navegar).
const UPDATE_CHECK_INTERVAL_MS = 60 * 60 * 1000;

export function PwaUpdatePrompt() {
  const {
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegisteredSW(_swUrl, registration) {
      if (!registration) return;
      setInterval(() => registration.update(), UPDATE_CHECK_INTERVAL_MS);
    },
    onRegisterError(error) {
      console.error('Falha ao registrar o service worker:', error);
    },
  });

  useEffect(() => {
    if (!needRefresh) return;
    toast('Nova versão disponível', {
      description: 'Salve o que estiver editando e atualize para usar a versão mais recente.',
      duration: Infinity,
      action: { label: 'Atualizar', onClick: () => updateServiceWorker(true) },
      cancel: { label: 'Depois', onClick: () => setNeedRefresh(false) },
    });
  }, [needRefresh, setNeedRefresh, updateServiceWorker]);

  return null;
}
