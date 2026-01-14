
import React, { useState, useMemo } from 'react';
import { 
  BookOpen, 
  ClipboardCheck, 
  GraduationCap, 
  Plus, 
  Trash2, 
  FileCode, 
  FileText, 
  Loader2, 
  CheckCircle2, 
  AlertCircle, 
  FileUp, 
  ArrowRight, 
  Info, 
  FileQuestion, 
  MessageSquareText,
  UserCheck,
  Zap,
  Download,
  ListChecks,
  ChevronRight,
  Cpu
} from 'lucide-react';
import { RubricCriterion, TrainingMaterial, FileContent, GradingResult, SectionGrade } from './types';
import { GeminiService } from './services/geminiService';

const App: React.FC = () => {
  // State
  const [activeTab, setActiveTab] = useState<'setup' | 'grade'>('setup');
  const [materials, setMaterials] = useState<TrainingMaterial[]>([]);
  const [examStatement, setExamStatement] = useState<FileContent | null>(null);
  const [aiResolution, setAiResolution] = useState<FileContent | null>(null);
  const [examInstructions, setExamInstructions] = useState<string>('');
  const [rubric, setRubric] = useState<RubricCriterion[]>([
    { id: '1', name: 'Calidad del Código', maxPoints: 2, description: 'Uso correcto de funciones en R, legibilidad, comentarios técnicos y eficiencia algorítmica.' },
    { id: '2', name: 'Interpretación de Resultados', maxPoints: 2, description: 'Capacidad para analizar los outputs estadísticos y extraer conclusiones correctas.' },
    { id: '3', name: 'Presentación del Informe', maxPoints: 3, description: 'Formato profesional, estructura lógica del documento y claridad en la exposición de ideas.' },
    { id: '4', name: 'Originalidad de las explicaciones', maxPoints: 3, description: 'Dado que el alumno va a utilizar la IA generativa (ChatGPT, Gemini, Claude, etc.) para la resolución del problema, en este apartado premiaremos la originalidad de los comentarios y esto va en línea también con la nota del examen oral. SI todas las explicaciones son excesivamente formales, las fórmulas están todas excesivamente parecidas a lo que aparece en los libros (subindices, variables, etc.) nos estaría indicando que el alumno no ha cambiado ningún comentario de los que le ha proporcionado la IA, por lo que debemos restar nota, es decir, del máximo de ese apartado ponerle muy poca nota o incluso un cero si se nota claramente que el alumno no ha cambiado nada. Si por el contrario se observa que existe originalidad en los comentarios, y la nota del oral es alta, deberemos premiar al alumno con una nota cercana al máximo de ese apartado.' }
  ]);
  
  const [studentName, setStudentName] = useState('');
  const [studentId, setStudentId] = useState('');
  const [interviewScore, setInterviewScore] = useState<number>(5);
  const [codeFiles, setCodeFiles] = useState<FileContent[]>([]);
  const [docFiles, setDocFiles] = useState<FileContent[]>([]);
  const [isGrading, setIsGrading] = useState(false);
  const [result, setResult] = useState<GradingResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Estimación de carga
  const contextLoad = useMemo(() => {
    let totalSize = 0;
    materials.forEach(m => totalSize += m.data.length);
    if (examStatement) totalSize += examStatement.data.length;
    if (aiResolution) totalSize += aiResolution.data.length;
    codeFiles.forEach(f => totalSize += f.data.length);
    docFiles.forEach(f => totalSize += f.data.length);
    const percentage = Math.min((totalSize / 15000000) * 100, 100); 
    return {
      percentage,
      isHigh: percentage > 80,
      label: percentage > 80 ? 'Crítico' : percentage > 50 ? 'Alto' : 'Normal'
    };
  }, [materials, examStatement, aiResolution, codeFiles, docFiles]);

  const getSupportedMimeType = (fileName: string, browserMimeType: string): string => {
    const extension = fileName.split('.').pop()?.toLowerCase();
    if (extension === 'r' || extension === 'rmd' || extension === 'txt' || extension === 'csv') return 'text/plain';
    if (extension === 'pdf') return 'application/pdf';
    if (extension === 'html' || extension === 'htm') return 'text/html';
    return browserMimeType || 'text/plain';
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>, type: 'material' | 'code' | 'doc' | 'statement' | 'ai') => {
    const files = e.target.files;
    if (!files) return;
    const newFiles: FileContent[] = [];
    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      const reader = new FileReader();
      const promise = new Promise<FileContent>((resolve) => {
        reader.onload = (event) => {
          const base64 = (event.target?.result as string).split(',')[1];
          resolve({ name: file.name, mimeType: getSupportedMimeType(file.name, file.type), data: base64 });
        };
      });
      reader.readAsDataURL(file);
      newFiles.push(await promise);
    }
    if (type === 'material') setMaterials(prev => [...prev, ...newFiles]);
    else if (type === 'code') setCodeFiles(prev => [...prev, ...newFiles]);
    else if (type === 'statement') setExamStatement(newFiles[0]);
    else if (type === 'ai') setAiResolution(newFiles[0]);
    else setDocFiles(prev => [...prev, ...newFiles]);
    e.target.value = '';
  };

  const updateCriterion = (id: string, field: keyof RubricCriterion, value: string | number) => {
    setRubric(rubric.map(r => r.id === id ? { ...r, [field]: value } : r));
  };

  const downloadMarkdownReport = () => {
    if (!result) return;

    let sectionsMarkdown = '';
    result.sections.forEach(s => {
      sectionsMarkdown += `| **${s.name}** | **${s.score.toFixed(2)}** | **${s.maxScore}** | ${s.comments} |\n`;
      if (s.subsections) {
        s.subsections.forEach(sub => {
          sectionsMarkdown += `| &nbsp;&nbsp;&nbsp;↳ *${sub.name}* | *${sub.score.toFixed(2)}* | *${sub.maxScore}* | ${sub.comments} |\n`;
        });
      }
    });

    const markdownContent = `
# Informe de Evaluación Académica

**Alumno:** ${studentName}
**ID:** ${studentId}
**Nota de Entrevista:** ${interviewScore} / 10
**Nota Final (Escala 10):** ${result.totalScore.toFixed(2)} / 10

---

## Detalle por Apartados y Subapartados

| Apartado / Subapartado | Nota | Máximo | Observaciones |
| :--- | :---: | :---: | :--- |
${sectionsMarkdown}

---

## Valoración del Factor Corrector (Entrevista)
${result.interviewScoreImpact}

## Conclusión General
${result.overallSummary}

---
*Generado automáticamente por GradeAI - ${new Date().toLocaleDateString()}*
    `.trim();

    const blob = new Blob([markdownContent], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `Calificacion_${studentName.replace(/\s+/g, '_')}_${studentId}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const startGrading = async () => {
    if (!studentName || !studentId) { setError('Introduce nombre e ID.'); return; }
    if (codeFiles.length === 0 && docFiles.length === 0) { setError('Sube archivos del examen.'); return; }
    setIsGrading(true); setResult(null); setError(null);
    const gemini = new GeminiService();
    try {
      const gradingResult = await gemini.gradeExam(
        materials, 
        rubric, 
        studentName, 
        studentId, 
        [...codeFiles, ...docFiles], 
        examStatement || undefined, 
        examInstructions, 
        interviewScore,
        aiResolution || undefined
      );
      setResult(gradingResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al calificar.');
    } finally { setIsGrading(false); }
  };

  const renderSectionRow = (s: SectionGrade, isSub = false) => (
    <React.Fragment key={`${s.name}-${isSub ? 'sub' : 'main'}`}>
      <tr className={`${isSub ? 'bg-slate-50/50' : 'bg-white border-t border-slate-200'}`}>
        <td className={`py-3 px-4 ${isSub ? 'pl-10 text-slate-500 italic text-sm' : 'font-bold text-slate-800'}`}>
          {isSub && <ChevronRight className="w-3 h-3 inline mr-1 opacity-50" />}
          {s.name}
        </td>
        <td className={`py-3 px-4 text-center ${isSub ? 'text-slate-600' : 'font-black text-indigo-600'}`}>
          {s.score.toFixed(1)}
        </td>
        <td className="py-3 px-4 text-center text-slate-400 text-xs font-bold">
          {s.maxScore}
        </td>
        <td className={`py-3 px-4 text-xs leading-relaxed ${isSub ? 'text-slate-500' : 'text-slate-700'}`}>
          {s.comments}
        </td>
      </tr>
      {s.subsections?.map(sub => renderSectionRow(sub, true))}
    </React.Fragment>
  );

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-50">
      <nav className="w-full lg:w-72 bg-slate-900 text-white p-6 flex flex-col shrink-0 border-r border-slate-800">
        <div className="flex items-center gap-3 mb-10">
          <div className="bg-indigo-500 p-2.5 rounded-xl shadow-lg shadow-indigo-500/20">
            <GraduationCap className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">GradeAI</h1>
            <p className="text-[10px] text-indigo-400 font-bold uppercase tracking-widest">Corrector Inteligente</p>
          </div>
        </div>
        <div className="space-y-3 flex-1">
          <p className="text-xs font-bold text-slate-500 uppercase px-4 mb-2 tracking-wider">Flujo de trabajo</p>
          <button onClick={() => setActiveTab('setup')} className={`w-full flex items-center justify-between px-4 py-3.5 rounded-xl transition-all duration-200 group ${activeTab === 'setup' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'}`}>
            <div className="flex items-center gap-3">
              <BookOpen className="w-5 h-5" />
              <span className="font-medium">1. Entrenamiento</span>
            </div>
          </button>
          <button onClick={() => setActiveTab('grade')} className={`w-full flex items-center justify-between px-4 py-3.5 rounded-xl transition-all duration-200 group ${activeTab === 'grade' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'}`}>
            <div className="flex items-center gap-3">
              <ClipboardCheck className="w-5 h-5" />
              <span className="font-medium">2. Calificar Examen</span>
            </div>
          </button>
        </div>
        <div className="mt-auto pt-6 border-t border-slate-800 space-y-4 text-xs">
          <div className="bg-slate-800/50 rounded-lg p-3 space-y-3">
            <div className="flex items-center gap-2 text-slate-300 font-bold uppercase tracking-tighter">
              <Zap className="w-3 h-3 text-amber-400" /> Contexto: {Math.round(contextLoad.percentage)}%
            </div>
            <div className="w-full bg-slate-700 h-1.5 rounded-full overflow-hidden">
              <div className={`h-full transition-all ${contextLoad.isHigh ? 'bg-red-500' : 'bg-emerald-500'}`} style={{ width: `${contextLoad.percentage}%` }}></div>
            </div>
          </div>
        </div>
      </nav>

      <main className="flex-1 p-6 lg:p-12 overflow-y-auto w-full">
        {activeTab === 'setup' && (
          <div className="max-w-4xl mx-auto space-y-10">
            <header className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-slate-200 pb-8">
              <div>
                <h2 className="text-4xl font-extrabold text-slate-900 tracking-tight">Fase de Entrenamiento</h2>
                <p className="text-slate-500 mt-3 text-lg">Define materiales, enunciado y rúbrica.</p>
              </div>
              <button onClick={() => setActiveTab('grade')} className="flex items-center gap-2 px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-slate-800 shadow-xl">
                Ir a Calificar <ArrowRight className="w-4 h-4" />
              </button>
            </header>
            <div className="grid grid-cols-1 gap-10">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-10">
                <section className="space-y-6">
                  <div className="flex items-center gap-3"><FileQuestion className="w-6 h-6 text-indigo-600" /><h3 className="text-xl font-bold text-slate-800">Enunciado del Examen</h3></div>
                  {!examStatement ? (
                    <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-slate-200 rounded-2xl bg-white hover:bg-indigo-50 cursor-pointer group">
                      <FileUp className="w-8 h-8 text-slate-300 group-hover:text-indigo-500 mb-2" /><p className="text-xs text-slate-400 font-bold">Subir Enunciado</p>
                      <input type="file" className="hidden" onChange={(e) => handleFileUpload(e, 'statement')} />
                    </label>
                  ) : (
                    <div className="bg-white p-5 rounded-2xl border-2 border-indigo-100 flex items-center justify-between">
                      <div className="flex items-center gap-4 truncate"><FileText className="w-6 h-6 text-indigo-600" /><span className="text-sm font-bold text-slate-800">{examStatement.name}</span></div>
                      <button onClick={() => setExamStatement(null)} className="text-slate-300 hover:text-red-500 p-2"><Trash2 className="w-5 h-5" /></button>
                    </div>
                  )}
                </section>

                <section className="space-y-6">
                  <div className="flex items-center gap-3"><Cpu className="w-6 h-6 text-purple-600" /><h3 className="text-xl font-bold text-slate-800">Resolución AI (Referencia)</h3></div>
                  {!aiResolution ? (
                    <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-slate-200 rounded-2xl bg-white hover:bg-purple-50 cursor-pointer group">
                      <FileUp className="w-8 h-8 text-slate-300 group-hover:text-purple-500 mb-2" /><p className="text-xs text-slate-400 font-bold">Subir Resolución AI</p>
                      <input type="file" className="hidden" onChange={(e) => handleFileUpload(e, 'ai')} />
                    </label>
                  ) : (
                    <div className="bg-white p-5 rounded-2xl border-2 border-purple-100 flex items-center justify-between">
                      <div className="flex items-center gap-4 truncate"><Cpu className="w-6 h-6 text-purple-600" /><span className="text-sm font-bold text-slate-800">{aiResolution.name}</span></div>
                      <button onClick={() => setAiResolution(null)} className="text-slate-300 hover:text-red-500 p-2"><Trash2 className="w-5 h-5" /></button>
                    </div>
                  )}
                </section>
              </div>

              <section className="space-y-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3"><BookOpen className="w-6 h-6 text-blue-600" /><h3 className="text-xl font-bold text-slate-800">Material de Apoyo Académico</h3></div>
                  <label className="cursor-pointer bg-white border-2 border-slate-200 hover:border-blue-500 px-6 py-2 rounded-xl text-sm font-bold transition-all"><Plus className="w-4 h-4 inline mr-1" /> Añadir Material<input type="file" multiple className="hidden" onChange={(e) => handleFileUpload(e, 'material')} /></label>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {materials.map((m, idx) => (
                    <div key={idx} className="bg-white p-4 rounded-xl border border-slate-200 flex items-center justify-between"><span className="text-sm font-semibold truncate">{m.name}</span><button onClick={() => setMaterials(materials.filter((_, i) => i !== idx))} className="text-slate-300 hover:text-red-500"><Trash2 className="w-4 h-4" /></button></div>
                  ))}
                </div>
              </section>

              <section className="space-y-6">
                <div className="flex items-center gap-3"><MessageSquareText className="w-6 h-6 text-slate-600" /><h3 className="text-xl font-bold text-slate-800">Instrucciones Adicionales</h3></div>
                <textarea 
                  value={examInstructions}
                  onChange={(e) => setExamInstructions(e.target.value)}
                  placeholder="Ej: Se penaliza la falta de comentarios en el código..."
                  className="w-full bg-white border border-slate-200 rounded-2xl px-4 py-3 text-sm h-32 resize-none outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </section>

              <section className="space-y-6">
                <div className="flex items-center justify-between"><div className="flex items-center gap-3"><ListChecks className="w-6 h-6 text-amber-600" /><h3 className="text-xl font-bold text-slate-800">Rúbrica de Evaluación</h3></div><button onClick={() => setRubric([...rubric, { id: Date.now().toString(), name: '', maxPoints: 0, description: '' }])} className="bg-amber-500 hover:bg-amber-600 text-white px-6 py-2 rounded-xl text-sm font-bold shadow-lg flex items-center gap-2"><Plus className="w-4 h-4" /> Nuevo Criterio</button></div>
                {rubric.map((item) => (
                  <div key={item.id} className="bg-white p-6 rounded-2xl border border-slate-200 space-y-4 shadow-sm">
                    <div className="flex gap-4">
                      <input type="text" value={item.name} onChange={(e) => updateCriterion(item.id, 'name', e.target.value)} placeholder="Criterio" className="flex-1 bg-slate-50 border border-slate-200 rounded-xl px-4 py-2 text-sm font-semibold" />
                      <input type="number" value={item.maxPoints} onChange={(e) => updateCriterion(item.id, 'maxPoints', parseFloat(e.target.value))} className="w-24 bg-slate-50 border border-slate-200 rounded-xl px-4 py-2 text-sm text-center font-bold" />
                      <button onClick={() => setRubric(rubric.filter(r => r.id !== item.id))} className="p-2 text-slate-300 hover:text-red-500"><Trash2 className="w-5 h-5" /></button>
                    </div>
                    <textarea value={item.description} onChange={(e) => updateCriterion(item.id, 'description', e.target.value)} placeholder="Descripción..." className="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2 text-sm h-20 resize-none outline-none focus:ring-2 focus:ring-indigo-500" />
                  </div>
                ))}
              </section>
            </div>
          </div>
        )}

        {activeTab === 'grade' && (
          <div className="max-w-7xl mx-auto space-y-10 pb-20">
            <header className="border-b border-slate-200 pb-8"><h2 className="text-4xl font-extrabold text-slate-900 tracking-tight">Corrección de Alumno</h2></header>
            <div className="grid grid-cols-1 xl:grid-cols-12 gap-10">
              <div className="xl:col-span-5 space-y-8">
                <section className="bg-white rounded-3xl shadow-xl border border-slate-200 p-8 space-y-8">
                  <div className="space-y-4">
                    <label className="text-sm font-bold text-slate-700">Identificación</label>
                    <input type="text" value={studentName} onChange={(e) => setStudentName(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-2xl px-5 py-3.5" placeholder="Nombre del Alumno" />
                    <input type="text" value={studentId} onChange={(e) => setStudentId(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-2xl px-5 py-3.5" placeholder="ID / Matrícula" />
                  </div>
                  <div className="space-y-4 bg-indigo-50/50 p-6 rounded-2xl border border-indigo-100">
                    <div className="flex items-center gap-3 mb-2"><UserCheck className="w-5 h-5 text-indigo-600" /><h4 className="font-bold text-slate-800">Nota de la Entrevista</h4></div>
                    <div className="flex items-center gap-6">
                      <input type="range" min="1" max="10" step="0.5" value={interviewScore} onChange={(e) => setInterviewScore(parseFloat(e.target.value))} className="flex-1 h-2 bg-indigo-200 rounded-lg accent-indigo-600" />
                      <div className="bg-white border-2 border-indigo-500 text-indigo-700 w-14 h-14 rounded-2xl flex items-center justify-center font-black text-xl">{interviewScore}</div>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <label className="flex flex-col items-center justify-center w-full h-24 border-2 border-dashed border-slate-200 rounded-2xl bg-slate-50 hover:bg-white cursor-pointer group transition-all text-center p-2">
                      <FileCode className="w-5 h-5 text-indigo-500 mb-1" /><span className="text-[10px] font-bold text-slate-400 uppercase">CÓDIGO (.R, .RMD)</span><input type="file" multiple accept=".R,.Rmd" className="hidden" onChange={(e) => handleFileUpload(e, 'code')} />
                    </label>
                    <label className="flex flex-col items-center justify-center w-full h-24 border-2 border-dashed border-slate-200 rounded-2xl bg-slate-50 hover:bg-white cursor-pointer group transition-all text-center p-2">
                      <FileText className="w-5 h-5 text-emerald-500 mb-1" /><span className="text-[10px] font-bold text-slate-400 uppercase">MEMORIA (PDF, DOC, HTML)</span><input type="file" multiple className="hidden" onChange={(e) => handleFileUpload(e, 'doc')} />
                    </label>
                  </div>
                  <div className="space-y-2">
                    {[...codeFiles, ...docFiles].map((f, i) => <div key={i} className="text-[10px] font-bold text-slate-500 flex items-center justify-between bg-slate-100 p-2 rounded-lg"><span>{f.name}</span><button onClick={() => { setCodeFiles(codeFiles.filter(x => x !== f)); setDocFiles(docFiles.filter(x => x !== f)); }}><Trash2 className="w-3 h-3 text-red-400" /></button></div>)}
                  </div>
                  <button onClick={startGrading} disabled={isGrading} className="w-full bg-slate-900 hover:bg-indigo-600 disabled:bg-slate-300 text-white font-black py-5 rounded-2xl transition-all shadow-xl flex items-center justify-center gap-3">
                    {isGrading ? <><Loader2 className="w-6 h-6 animate-spin" /> CALIFICANDO...</> : <><CheckCircle2 className="w-6 h-6 text-emerald-400" /> CALIFICAR EXAMEN</>}
                  </button>
                  {error && <div className="p-4 bg-red-50 text-red-700 rounded-2xl border border-red-100 flex items-center gap-3"><AlertCircle className="shrink-0" /><span className="text-xs font-bold">{error}</span></div>}
                </section>
              </div>

              <div className="xl:col-span-7">
                {result ? (
                  <div className="bg-white rounded-3xl shadow-2xl border border-slate-200 overflow-hidden animate-in fade-in zoom-in-95 duration-500">
                    <div className="bg-gradient-to-br from-indigo-600 to-indigo-800 p-8 text-white flex items-center justify-between">
                      <div><h3 className="text-2xl font-black">{studentName}</h3><p className="text-indigo-200 text-xs font-bold">ID: {studentId}</p></div>
                      <div className="text-right"><div className="text-[10px] font-black uppercase tracking-widest opacity-70">Nota Final</div><div className="text-6xl font-black">{result.totalScore.toFixed(1)}</div></div>
                    </div>
                    <div className="p-8 space-y-8">
                      <div className="overflow-x-auto">
                        <table className="w-full border-collapse">
                          <thead>
                            <tr className="text-[10px] font-black text-slate-400 uppercase tracking-widest border-b-2 border-slate-100">
                              <th className="py-3 px-4 text-left">Apartado / Pregunta</th>
                              <th className="py-3 px-4 text-center w-20">Nota</th>
                              <th className="py-3 px-4 text-center w-16">Máx</th>
                              <th className="py-3 px-4 text-left">Observaciones Técnicas</th>
                            </tr>
                          </thead>
                          <tbody>{result.sections.map(s => renderSectionRow(s))}</tbody>
                        </table>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-6 border-t border-slate-100">
                        <div className="bg-indigo-50 p-5 rounded-2xl"><h4 className="text-xs font-black text-indigo-600 uppercase mb-2 flex items-center gap-2"><UserCheck className="w-4 h-4" /> Impacto Entrevista</h4><p className="text-xs text-slate-700 leading-relaxed font-medium italic">{result.interviewScoreImpact}</p></div>
                        <div className="bg-slate-50 p-5 rounded-2xl"><h4 className="text-xs font-black text-slate-500 uppercase mb-2 flex items-center gap-2"><Info className="w-4 h-4" /> Resumen Global</h4><p className="text-xs text-slate-700 leading-relaxed italic">{result.overallSummary}</p></div>
                      </div>
                      <button onClick={downloadMarkdownReport} className="w-full py-4 bg-slate-900 hover:bg-slate-800 text-white rounded-xl font-bold flex items-center justify-center gap-3 transition-all"><Download className="w-5 h-5 text-indigo-400" /> Descargar Informe de Calificación (.md)</button>
                    </div>
                  </div>
                ) : (
                  <div className="h-full min-h-[500px] border-4 border-dashed border-slate-100 rounded-[3rem] flex flex-col items-center justify-center text-slate-300 p-12 text-center">
                    <ListChecks className="w-16 h-16 mb-4 opacity-20" /><p className="text-sm font-medium">Sube los archivos y califica para ver el desglose por apartados.</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

export default App;
