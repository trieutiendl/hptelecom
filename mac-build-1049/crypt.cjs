const fs = require('node:fs');
const crypto = require('node:crypto');
const MAGIC = Buffer.from('HP-MAC-GCM1\0');

function keyBytes(value) {
  if (!/^[a-f0-9]{64}$/i.test(value || '')) throw new Error('Missing or invalid source key');
  return Buffer.from(value, 'hex');
}

function encrypt(input, key) {
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv('aes-256-gcm', keyBytes(key), iv);
  cipher.setAAD(MAGIC);
  const ciphertext = Buffer.concat([cipher.update(input), cipher.final()]);
  return Buffer.concat([MAGIC, iv, cipher.getAuthTag(), ciphertext]);
}

function decrypt(input, key) {
  if (input.length < MAGIC.length + 28 || !input.subarray(0, MAGIC.length).equals(MAGIC)) {
    throw new Error('Invalid encrypted source archive');
  }
  const offset = MAGIC.length;
  const decipher = crypto.createDecipheriv('aes-256-gcm', keyBytes(key), input.subarray(offset, offset + 12));
  decipher.setAAD(MAGIC);
  decipher.setAuthTag(input.subarray(offset + 12, offset + 28));
  return Buffer.concat([decipher.update(input.subarray(offset + 28)), decipher.final()]);
}

module.exports = {encrypt, decrypt};

if (require.main === module) {
  try {
    const [mode, inputPath, outputPath] = process.argv.slice(2);
    if (!['encrypt', 'decrypt'].includes(mode) || !inputPath || !outputPath) {
      throw new Error('Use: node crypt.cjs encrypt|decrypt input output');
    }
    const key = process.env.HP_MAP_MAC_SOURCE_KEY_1049;
    fs.writeFileSync(outputPath, module.exports[mode](fs.readFileSync(inputPath), key), {mode: 0o600});
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
