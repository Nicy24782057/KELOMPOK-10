import { DATA_MODE } from '../config'
import { apiDjango } from './django'
import { apiMock } from './mock'

// Antarmuka yang sama untuk kedua mode, sehingga halaman tidak perlu tahu sumber datanya.
export const api = DATA_MODE === 'api' ? apiDjango : apiMock
export { DATA_MODE }
