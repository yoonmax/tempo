import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    license: { fileName: 'licenses/dependencies.md' },
    // Keep the large, rarely changing 3D libraries out of the landing page.
    rolldownOptions: {
      output: {
        codeSplitting: {
          includeDependenciesRecursively: false,
          groups: [
            { name: 'webgl', test: /three\/build\/three\.module\.js/ },
            { name: 'geometry', test: /three\/build\/three\.core\.js/ },
          ],
        },
      },
    },
  },
})
