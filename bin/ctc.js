#!/usr/bin/env node
'use strict';
const { main } = require('../lib/ctc.js');
process.exitCode = main(process.argv.slice(2));
