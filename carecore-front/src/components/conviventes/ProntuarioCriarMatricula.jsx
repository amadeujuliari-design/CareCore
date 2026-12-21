import { SimNaoSelect, campoClasse, parseSimNao } from './ProntuarioFamilia';

/** Campos da ficha de matrícula do Criar & Tocar (escola + saúde complementar). */
export default function ProntuarioCriarMatricula({ formData, handleChange, setFormData }) {
  return (
    <div className="space-y-6">
      <div>
        <h3 className="mb-3 border-b pb-2 text-sm font-bold text-brand">Período no Criar & Tocar</h3>
        <div className="flex flex-wrap gap-4 text-sm">
          {['Manhã', 'Tarde'].map((opcao) => (
            <label key={opcao} className="flex items-center gap-2 font-semibold text-slate-700">
              <input
                type="radio"
                name="periodo_projeto"
                value={opcao}
                checked={formData.periodo_projeto === opcao}
                onChange={handleChange}
              />
              {opcao}
            </label>
          ))}
        </div>
        <p className="mt-2 text-xs text-slate-500">
          Instrumento, teoria e coral ficam nas turmas (Mapa de turmas / resumo abaixo).
        </p>
      </div>

      <div>
        <h3 className="mb-3 border-b pb-2 text-sm font-bold text-brand">Escolaridade do aluno</h3>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-gray-700">Matriculado em alguma escola?</label>
            <SimNaoSelect
              name="escola_matriculado"
              value={formData.escola_matriculado}
              onChange={(e) => setFormData((p) => ({ ...p, escola_matriculado: parseSimNao(e) }))}
            />
          </div>
          {formData.escola_matriculado && (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Nome da escola</label>
                <input type="text" name="escola_nome" value={formData.escola_nome || ''} onChange={handleChange} className={campoClasse()} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Período na escola</label>
                <select name="escola_periodo" value={formData.escola_periodo || ''} onChange={handleChange} className={campoClasse()}>
                  <option value="">Selecione</option>
                  <option value="Manhã">Manhã</option>
                  <option value="Tarde">Tarde</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Rede</label>
                <select name="escola_rede" value={formData.escola_rede || ''} onChange={handleChange} className={campoClasse()}>
                  <option value="">Selecione</option>
                  <option value="Pública">Pública</option>
                  <option value="Particular">Particular</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Nível</label>
                <select name="escola_nivel" value={formData.escola_nivel || ''} onChange={handleChange} className={campoClasse()}>
                  <option value="">Selecione</option>
                  <option value="Ensino Infantil">Ensino Infantil</option>
                  <option value="Fundamental">Fundamental</option>
                  <option value="Ensino Médio">Ensino Médio</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Série / ano</label>
                <input type="text" name="escola_serie" value={formData.escola_serie || ''} onChange={handleChange} className={campoClasse()} placeholder="Ex.: 5º ano" />
              </div>
            </>
          )}
        </div>
      </div>

      <div>
        <h3 className="mb-3 border-b pb-2 text-sm font-bold text-brand">Informações complementares</h3>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-gray-700">Possui algum tipo de deficiência?</label>
            <SimNaoSelect
              name="possui_deficiencia"
              value={formData.possui_deficiencia}
              onChange={(e) => setFormData((p) => ({ ...p, possui_deficiencia: parseSimNao(e) }))}
            />
          </div>
          {formData.possui_deficiencia && (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Qual?</label>
                <input type="text" name="deficiencia_qual" value={formData.deficiencia_qual || ''} onChange={handleChange} className={campoClasse()} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Possui laudo?</label>
                <SimNaoSelect
                  name="deficiencia_laudo"
                  value={formData.deficiencia_laudo}
                  onChange={(e) => setFormData((p) => ({ ...p, deficiencia_laudo: parseSimNao(e) }))}
                />
              </div>
            </>
          )}
          <div>
            <label className="mb-1 block text-xs font-semibold text-gray-700">
              Deficiência de neurodesenvolvimento (autismo, paralisia etc.)?
            </label>
            <SimNaoSelect
              name="possui_neurodesenvolvimento"
              value={formData.possui_neurodesenvolvimento}
              onChange={(e) => setFormData((p) => ({ ...p, possui_neurodesenvolvimento: parseSimNao(e) }))}
            />
          </div>
          {formData.possui_neurodesenvolvimento && (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Qual?</label>
                <input
                  type="text"
                  name="neurodesenvolvimento_qual"
                  value={formData.neurodesenvolvimento_qual || ''}
                  onChange={handleChange}
                  className={campoClasse()}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-gray-700">Possui laudo?</label>
                <SimNaoSelect
                  name="neurodesenvolvimento_laudo"
                  value={formData.neurodesenvolvimento_laudo}
                  onChange={(e) => setFormData((p) => ({ ...p, neurodesenvolvimento_laudo: parseSimNao(e) }))}
                />
              </div>
            </>
          )}
          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-gray-700">Indicação médica / problemas de saúde</label>
            <textarea
              name="saude_problema_qual"
              value={formData.saude_problema_qual || ''}
              onChange={(e) => setFormData((p) => ({
                ...p,
                saude_problema_qual: e.target.value,
                saude_problema: e.target.value.trim() ? true : p.saude_problema,
              }))}
              rows={2}
              className={campoClasse()}
            />
          </div>
          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-gray-700">Restrições alimentares</label>
            <textarea
              name="restricao_alimentar"
              value={formData.restricao_alimentar || ''}
              onChange={handleChange}
              rows={2}
              className={campoClasse()}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
