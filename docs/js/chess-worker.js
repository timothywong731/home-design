import { reply } from './table-rules.js';
self.onmessage = ({data}) => self.postMessage(reply(data.board,data.level));
